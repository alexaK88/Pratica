from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.core.config import settings
from backend.core.demo_middleware import install_demo_protection
from backend.core.session_context import current_owner
from backend.navigator.inbox import IntakeAnalysis, create_inbox_router
from backend.navigator.workspace import create_workspace_router
from backend.core.document_models import DocumentAnalysis, DocumentAction
from backend.storage import database
from test_pratica_workspace import make_pdf, HEADERS
import pytest

@pytest.fixture
def app(tmp_path,monkeypatch):
    for key,value in dict(demo_mode=True,demo_secure_cookie=False,demo_session_secret='a'*64,demo_password='',gemini_api_key='synthetic-key',demo_ai_budget=4,demo_session_ai_budget=2).items(): monkeypatch.setattr(settings,key,value)
    monkeypatch.setattr(database,'DB_PATH',tmp_path/'cases.db'); database.init_database()
    def analyze(pdf):
        return IntakeAnalysis(goal='residence_permit_renewal',goal_evidence='Rinnovo',goal_page=1,suggested_permit='student',permit_evidence='Motivi di studio',permit_page=1,suggested_problem='paperwork',problem_evidence='Additional evidence requested',problem_page=1,analysis=DocumentAnalysis(document_type='notice',title='Synthetic notice',language='it',summary='Additional evidence requested.',fields=[],missing_information=[],warnings=[],requested_actions=[DocumentAction(instruction='Provide enrolment evidence',page=1,evidence='Attestazione di iscrizione',date_as_written='15 dicembre 2026')]))
    app=FastAPI();app.include_router(create_inbox_router(lambda:True,current_owner.get,analyze));app.include_router(create_workspace_router(lambda:True,current_owner.get));install_demo_protection(app);return app

def inspect(c,consent='true'):
    return c.post('/api/navigator/inbox/inspect',files={'file':('notice.pdf',make_pdf(),'application/pdf')},data={'consent':consent},headers=HEADERS)

def test_document_to_case(app):
    with TestClient(app) as c,TestClient(app) as other:
        d=inspect(c).json(); assert d['suggested_permit']=='student'; body={'token':d['token'],'goal':d['goal'],'answers':{'city':'Torino','permit':'student','problem':d['suggested_problem']},'approved_actions':[0],'reviewed':True}
        assert other.post('/api/navigator/inbox/confirm',json=body,headers=HEADERS).status_code==404
        assert c.post('/api/navigator/inbox/confirm',json={**body,'approved_actions':[1]},headers=HEADERS).status_code==422
        r=c.post('/api/navigator/inbox/confirm',json=body,headers=HEADERS);assert r.status_code==201,r.text
        w=r.json();assert w['case']['documents'][0]['analysis']['title']=='Synthetic notice';assert w['next_step_id'].startswith('doc-');assert w['plan']['steps'][0]['title']=='Provide enrolment evidence';assert 'post' in w['plan']['service_categories'];assert 'university' in w['plan']['service_categories'] and 'patronato' in w['plan']['service_categories']
        assert c.post('/api/navigator/inbox/confirm',json=body,headers=HEADERS).status_code==404
        assert c.get('/api/navigator/workspaces/'+w['case']['id']).json()==w
        url=f"/api/navigator/workspaces/{w['case']['id']}/reminders/{w['next_step_id']}"
        assert other.get(url).status_code==404
        cal=c.get(url);assert cal.status_code==200;assert 'DTSTART;VALUE=DATE:20261215' in cal.text
        r=c.patch('/api/navigator/workspaces/'+w['case']['id'],json={'expected_updated_at':w['case']['updated_at'],'proposal_id':w['next_step_id'],'checked':False},headers=HEADERS);assert r.status_code==200
        assert c.get(url).status_code==404

def test_consent_and_budget(app):
    with TestClient(app) as c:
        assert inspect(c,'false').status_code==400
        assert inspect(c).status_code==200
        assert inspect(c).status_code==429

def test_disabled_mode_has_actionable_error():
    app=FastAPI();app.include_router(create_workspace_router(lambda:False,current_owner.get));
    with TestClient(app) as c:
        r=c.post('/api/navigator/workspaces',json={'goal':'hospitality'},headers=HEADERS);assert r.status_code==503;assert 'DEMO_MODE=true' in r.json()['detail']


def test_date_parser_refuses_incomplete_or_ambiguous_dates():
    from backend.navigator.reminders import written_date
    from datetime import date
    assert written_date('15 dicembre 2026')==date(2026,12,15)
    assert written_date('2026-12-15')==date(2026,12,15)
    assert written_date('15/12/2026')==date(2026,12,15)
    for text in ['15 December','within 10 days','03/04/2026','31/02/2026','2026-12-15 09:00']:
        assert written_date(text) is None

def test_photo_intake_starts_a_case(app):
    import pymupdf
    with pymupdf.open() as doc:
        page=doc.new_page(width=320,height=400);page.insert_text((20,40),'Synthetic notice')
        photo=page.get_pixmap().tobytes('jpeg')
    with TestClient(app) as c:
        r=c.post('/api/navigator/inbox/inspect',files={'file':('notice.jpg',photo,'image/jpeg')},data={'consent':'true'},headers=HEADERS)
        assert r.status_code==200,r.text
        d=r.json()
        r=c.post('/api/navigator/inbox/confirm',json={'token':d['token'],'goal':d['goal'],'answers':{'city':'Torino','permit':'student'},'approved_actions':[0],'reviewed':True},headers=HEADERS)
        assert r.status_code==201,r.text
        assert r.json()['case']['documents'][0]['page_count']==1
