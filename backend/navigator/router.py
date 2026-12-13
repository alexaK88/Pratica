from pathlib import Path
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Request, Query
from fastapi.responses import FileResponse
from .plans import build_plan
from .nearby import nearby
from .journey_geo import geocode_addresses
from typing import Annotated
from pydantic import StringConstraints
from pydantic import BaseModel, ConfigDict, Field
from urllib.parse import urlsplit

STATIC = Path(__file__).parent / 'static'
CSP = "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"

class NearbyRequest(BaseModel):
    model_config=ConfigDict(extra="forbid",allow_inf_nan=False)
    category:Literal["post","questura","registry","lawyer","community"]
    lat:float=Field(ge=-90,le=90)
    lon:float=Field(ge=-180,le=180)
    consent:Literal[True]

class GeocodeRequest(BaseModel):
    model_config=ConfigDict(extra="forbid")
    addresses:list[Annotated[str,StringConstraints(strip_whitespace=True,min_length=4,max_length=400)]]=Field(min_length=1,max_length=4)
    consent:Literal[True]

def create_router(enabled, owner_context, spa=False):
    router=APIRouter()
    def owner(request: Request):
        if not enabled(): raise HTTPException(503,'Navigator requires DEMO_MODE=true.')
        uid=request.scope.get('session',{}).get('owner_id')
        if not uid or uid=='local' or owner_context()!=uid: raise HTTPException(403,'Isolated browser session required.')
        return uid
    @router.get('/navigator',include_in_schema=False)
    def page(uid=Depends(owner)):
        from fastapi.responses import RedirectResponse
        if spa:
            return RedirectResponse("/", status_code=307)
        return FileResponse(STATIC/'index.html',headers={'Cache-Control':'no-store','Content-Security-Policy':CSP,'Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff'})
    @router.get('/navigator/app.js',include_in_schema=False)
    def js(uid=Depends(owner)): return FileResponse(STATIC/'app.js',media_type='application/javascript')
    @router.get('/navigator/style.css',include_in_schema=False)
    def css(uid=Depends(owner)): return FileResponse(STATIC/'style.css',media_type='text/css')
    @router.get('/api/navigator/plan')
    def plan(goal:Literal['residence_permit_renewal','hospitality','residence_change'],city:str=Query('',max_length=80),permit:Literal['','student','work','family','other']='',housing:Literal['','rent','hosted','unresolved']='',guest:Literal['','non_eu','eu','unsure']='',registration:Literal['','yes','no','unsure']='',problem:Literal['','paperwork','legal','language']='',copies:Literal['','yes','no']='',uid=Depends(owner)):
        if city and not all(c.isalpha() or c in " -’'." for c in city): raise HTTPException(422,'Enter an Italian municipality only, not a street address.')
        return build_plan(goal,city,permit,housing,guest,registration,problem,copies)
    @router.post("/api/navigator/nearby")
    def proximity(body:NearbyRequest,request:Request,uid=Depends(owner)):
        origin=request.headers.get("Origin")
        if request.headers.get("X-Pratica-Connect")!="1" or (origin and urlsplit(origin).netloc.casefold()!=request.headers.get("host","").casefold()):raise HTTPException(403,"Same-origin request required.")
        return nearby(body.category,body.lat,body.lon)
    @router.post('/api/navigator/journey/geocode')
    def geocode(body:GeocodeRequest,request:Request,uid=Depends(owner)):
        origin=request.headers.get('Origin')
        if request.headers.get('X-Pratica-Connect')!='1' or (origin and urlsplit(origin).netloc.casefold()!=request.headers.get('host','').casefold()):raise HTTPException(403,'Same-origin request required.')
        return geocode_addresses(body.addresses)
    return router

def install_navigator(app):
    from backend.core.config import settings
    from backend.core.session_context import current_owner
    app.include_router(create_router(lambda:settings.demo_mode,current_owner.get, spa=(STATIC.parents[2] / "frontend" / "dist" / "index.html").is_file()))
