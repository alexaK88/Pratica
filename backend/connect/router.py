from pathlib import Path
import hashlib
import json
from urllib.parse import urlsplit
from typing import Literal
from fastapi import APIRouter, HTTPException, Request, Depends, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from .store import ConnectStore, StoreError
from .directory import services, PROVIDERS, DIRECTORIES
from .places import live_places

STATIC = Path(__file__).parent / 'static'

class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)

class CreateConsultation(Strict):
    case_id: str = Field(min_length=1,max_length=100)
    provider_id: str = Field(min_length=1,max_length=80)
    question: str = Field(min_length=10,max_length=1200)
    include_tasks: bool = False
    include_notes: bool = False
    consent: Literal[True]
    preview_version: str = Field(pattern=r"^[0-9a-f]{64}$")

class Claim(Strict):
    token: str = Field(min_length=40,max_length=64)

class Action(Strict):
    action: Literal['accept','decline','review','revoke']
    review: str = Field(default='',max_length=2000)


def create_router(db_path, list_cases, get_case, enabled, owner_context, spa=False):
    router = APIRouter()
    store = ConnectStore(db_path)

    def owner(request: Request):
        if not enabled():
            raise HTTPException(503, 'Connect requires DEMO_MODE=true and signed sessions.')
        session = request.scope.get('session', {})
        uid = session.get('owner_id')
        if not uid or uid == 'local' or owner_context() != uid:
            raise HTTPException(403, 'An isolated Pratica browser session is required.')
        if request.method not in ('GET','HEAD','OPTIONS'):
            origin = request.headers.get('Origin')
            if request.headers.get('X-Pratica-Connect') != '1' or (origin and urlsplit(origin).netloc.casefold() != request.headers.get('host','').casefold()):
                raise HTTPException(403, 'Same-origin application request required.')
        return uid

    def execute(fn, *args):
        try:
            return fn(*args)
        except StoreError as e:
            raise HTTPException(e.status, e.message) from e

    def data(case):
        return case.model_dump(mode='json') if hasattr(case,'model_dump') else case

    def brief(case):
        c=data(case)
        return {'id':c['id'],'procedure':c['procedure'],'municipality':c['municipality'],'status':c['status']}

    def preview_data(case):
        c=data(case)
        result={**brief(c), 'tasks':[{'title':str(t['title'])[:200], 'status':t['status']} for t in c.get('tasks',[])[:30]],'notes':[str(n)[:500] for n in c.get('analysis_notes',[])[:10]]}
        result['preview_version']=hashlib.sha256(json.dumps(result,sort_keys=True).encode()).hexdigest()
        return result

    @router.get('/connect', include_in_schema=False)
    def page(uid=Depends(owner)):
        from fastapi.responses import RedirectResponse
        if spa:
            return RedirectResponse("/professional", status_code=307)
        return FileResponse(STATIC/'index.html', headers={'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; connect-src 'self'; frame-src https://www.openstreetmap.org; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"})

    @router.get('/connect/app.js',include_in_schema=False)
    def js(uid=Depends(owner)):
        return FileResponse(STATIC/'app.js', media_type='application/javascript')

    @router.get('/connect/style.css',include_in_schema=False)
    def css(uid=Depends(owner)):
        return FileResponse(STATIC/'style.css', media_type='text/css')

    @router.get('/api/connect/cases')
    def cases(uid=Depends(owner)):
        return [brief(c) for c in list_cases()]

    @router.get('/api/connect/cases/{case_id}/preview')
    def preview(case_id:str,uid=Depends(owner)):
        case=get_case(case_id)
        if case is None: raise HTTPException(404,'Case not found.')
        return preview_data(case)

    @router.get('/api/connect/providers')
    def providers(uid=Depends(owner)):
        return PROVIDERS

    @router.get('/api/connect/services')
    def service_search(city:str=Query(min_length=1,max_length=100),procedure:str=Query(default='unknown',max_length=50),uid=Depends(owner)):
        return services(city.strip(),procedure)

    @router.get('/api/connect/places')
    def places(city:str=Query(min_length=1,max_length=100),category:str=Query(max_length=30),uid=Depends(owner)):
        if category not in DIRECTORIES: raise HTTPException(400,'Unknown service category.')
        return live_places(city.strip(),category)

    @router.post('/api/connect/consultations',status_code=201)
    def create(body:CreateConsultation,uid=Depends(owner)):
        if body.provider_id not in {p['id'] for p in PROVIDERS}:
            raise HTTPException(400,'Unknown demo provider.')
        case=get_case(body.case_id)
        if case is None: raise HTTPException(404,'Case not found.')
        c=preview_data(case)
        if c['preview_version']!=body.preview_version:
            raise HTTPException(409,'Case changed since your preview. Refresh and review the shared fields again.')
        snapshot={k:c[k] for k in ('procedure','municipality','status')}
        if body.include_tasks: snapshot['tasks']=c['tasks']
        if body.include_notes: snapshot['notes']=c['notes']
        consultation, token=execute(store.create,uid,body.provider_id,body.case_id,snapshot,body.question)
        return {'consultation':consultation,'invite_token':token}

    @router.get('/api/connect/consultations')
    def consultations(role:Literal['personal','professional']='personal',uid=Depends(owner)):
        return execute(store.list,uid,role)

    @router.post('/api/connect/claim')
    def claim(body:Claim,uid=Depends(owner)):
        return execute(store.claim,uid,body.token)

    @router.post('/api/connect/consultations/{cid}/action')
    def act(cid:str,body:Action,uid=Depends(owner)):
        if body.action=='review' and len(body.review)<10:
            raise HTTPException(422,'Write a review of at least 10 characters.')
        return execute(store.act,uid,cid,body.action,body.review)

    return router


def install_connect(app):
    from backend.core.config import settings
    from backend.core.session_context import current_owner
    from backend.storage.database import get_case, list_cases
    db_path=Path(__file__).resolve().parents[2]/'data'/'connect.sqlite3'
    app.include_router(create_router(db_path,list_cases,get_case,lambda:settings.demo_mode,current_owner.get, spa=(STATIC.parents[2] / "frontend" / "dist" / "index.html").is_file()))
