from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.core.config import settings
from backend.core.demo_middleware import install_demo_protection
from backend.core.session_context import current_owner
from backend.navigator.workspace import create_workspace_router
from backend.navigator.forms import install_forms
from backend.storage import database
import pymupdf
import pytest
import json

HEADERS={'X-Pratica-Connect':'1'}

@pytest.fixture
def app(tmp_path,monkeypatch):
    monkeypatch.setattr(database,'DB_PATH',tmp_path/'cases.db')
    monkeypatch.setattr(settings,'demo_mode',True)
    monkeypatch.setattr(settings,'demo_secure_cookie',False)
    monkeypatch.setattr(settings,'demo_session_secret','a'*64)
    monkeypatch.setattr(settings,'demo_password','')
    database.init_database()
    app=FastAPI();app.include_router(create_workspace_router(lambda:True,current_owner.get));install_forms(app);install_demo_protection(app)
    return app


def start(c,goal='residence_permit_renewal',answers=None):
    r=c.post('/api/navigator/workspaces',json={'goal':goal,'answers':answers or {}},headers=HEADERS);assert r.status_code==201,r.text;return r.json()

def patch(c,w,**data):
    return c.patch('/api/navigator/workspaces/'+w['case']['id'],json={'expected_updated_at':w['case']['updated_at'],**data},headers=HEADERS)

def test_start_without_ai_or_mandatory_fields(app):
    with TestClient(app) as c:
        w=start(c);assert w['plan']['steps'];assert w['next_step_id'];assert w['case']['navigator_profile']['answers']['city']=='';assert w['case']['status']=='needs_review'
        assert len(w['case']['tasks'])==len(w['plan']['steps']);assert w['case']['sources']
        assert c.get('/api/navigator/workspaces/'+w['case']['id']).json()==w

def test_progress_and_recalculate(app):
    with TestClient(app) as c:
        w=start(c,answers={'city':'Pavia','permit':'student','housing':'hosted'})
        r=patch(c,w,step_id='permit-channel',checked=True);assert r.status_code==200,r.text;w=r.json();assert w['next_step_id']=='permit-prepare';assert w['case']['tasks'][0]['status']=='completed'
        r=patch(c,w,document_id='study',checked=True);assert r.status_code==200;w=r.json()
        r=patch(c,w,answers={'city':'Pavia','permit':'student','housing':'rent'});assert r.status_code==200;w=r.json();assert w['case']['navigator_profile']['reviewed_steps']==['permit-channel'];assert w['case']['navigator_profile']['available_documents']==['study']
        r=patch(c,w,answers={'city':'Pavia','permit':'work'});assert r.status_code==200;w=r.json();assert not w['case']['navigator_profile']['reviewed_steps'];assert not w['case']['navigator_profile']['available_documents'];assert 'post' not in w['plan']['service_categories']

def test_isolation_and_version_conflict(app):
    with TestClient(app) as a,TestClient(app) as b:
        w=start(a,'hospitality');u='/api/navigator/workspaces/'+w['case']['id'];assert b.get(u).status_code==404
        assert patch(b,w,answers={'guest':'eu'}).status_code==404
        r=patch(a,w,answers={'guest':'non_eu'});assert r.status_code==200
        assert patch(a,w,answers={'guest':'eu'}).status_code==409
        assert patch(a,r.json(),step_id='made-up',checked=True).status_code==422
        assert a.patch(u,json={'expected_updated_at':r.json()['case']['updated_at'],'answers':{'guest':'eu'}}).status_code==403

def make_pdf():
    with pymupdf.open() as doc:
        page=doc.new_page();w=pymupdf.Widget();w.field_name='Comune';w.field_type=pymupdf.PDF_WIDGET_TYPE_TEXT;w.rect=pymupdf.Rect(40,40,230,65);w.field_value='';page.add_widget(w)
        return doc.tobytes()

def test_fill_pdf_actual_output(app):
    pdf=make_pdf()
    with TestClient(app) as c:
        files={'file':('blank.pdf',pdf,'application/pdf')}
        r=c.post('/api/navigator/forms/inspect',files=files,data={'consent':'true'},headers=HEADERS);assert r.status_code==200,r.text; info=r.json();assert info['fields'][0]['label']=='Comune'
        body={'digest':info['digest'],'values':{info['fields'][0]['id']:'Pavia'}}
        r=c.post('/api/navigator/forms/fill',files=files,data={'consent':'true','payload':json.dumps(body)},headers=HEADERS);assert r.status_code==200,r.text
        with pymupdf.open(stream=r.content,filetype='pdf') as out: assert next(out[0].widgets()).field_value=='Pavia'
        body['digest']='0'*64
        assert c.post('/api/navigator/forms/fill',files=files,data={'consent':'true','payload':json.dumps(body)},headers=HEADERS).status_code==409
        assert c.post('/api/navigator/forms/inspect',files=files,data={'consent':'false'},headers=HEADERS).status_code==400
        assert c.post('/api/navigator/forms/inspect',files=files,data={'consent':'true'}).status_code==403

def test_invalid_form_rejected(app):
    with TestClient(app) as c:
        assert c.post('/api/navigator/forms/inspect',files={'file':('bad.pdf',b'not pdf','application/pdf')},data={'consent':'true'},headers=HEADERS).status_code==400

def test_approved_document_request_becomes_actual_task(app):
    from backend.core.document_models import DocumentReport,DocumentAnalysis,DocumentAction
    import sqlite3
    with TestClient(app) as c:
        w=start(c,'hospitality',{'city':'Pavia'})
        cid=w['case']['id']
        with sqlite3.connect(database.DB_PATH) as db: uid=db.execute('SELECT owner_id FROM cases WHERE id=?',(cid,)).fetchone()[0]
        token=current_owner.set(uid)
        try:
            def attach(case):
                case.documents.append(DocumentReport(page_count=1,model='synthetic-test',analysis=DocumentAnalysis(document_type='letter',title='Synthetic notice',language='it',summary='Sample',fields=[],missing_information=[],warnings=[],requested_actions=[DocumentAction(instruction='Provide the requested attachment',page=1,evidence='Please provide the attachment',date_as_written='15 December')])));return case
            database.update_case(cid,attach)
        finally:current_owner.reset(token)
        w=c.get('/api/navigator/workspaces/'+cid).json()
        proposal=w['plan']['document_proposals'][0]
        assert proposal['id'] not in {s['id'] for s in w['plan']['steps']}
        r=patch(c,w,proposal_id=proposal['id'],checked=True);assert r.status_code==200,r.text;w=r.json()
        assert w['next_step_id']==proposal['id'] and w['plan']['steps'][0]['action'] is None
        assert w['case']['tasks'][0]['deadline'] is None and not w['case']['tasks'][0]['source_ids']
        r=patch(c,w,step_id=proposal['id'],checked=True);assert r.status_code==200;w=r.json()
        r=patch(c,w,proposal_id=proposal['id'],checked=False);assert r.status_code==200;w=r.json();assert proposal['id'] not in w['case']['navigator_profile']['reviewed_steps']
