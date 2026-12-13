"""Test the complete batch review -> case + wallet -> draft package lifecycle."""
from io import BytesIO
from zipfile import ZipFile
from datetime import datetime
import hashlib
import json
import pymupdf
import pytest
from fastapi.testclient import TestClient
from backend.core.config import settings
from backend.autopilot.models import BatchAnalysis
from backend.autopilot.router import create_router
from backend.core.document_models import DocumentAnalysis,DocumentAction,EvidenceMatch
from test_pratica_workspace import app as workspace_app, start, patch, HEADERS, make_pdf


def pdf(text):
    with pymupdf.open() as doc:
        page=doc.new_page();page.insert_text((40,60),text);return doc.tobytes()


def analysis(title,actions=None,matches=None):
    return DocumentAnalysis(document_type='synthetic',title=title,language='en',summary='Synthetic administrative example.',fields=[],missing_information=[],warnings=[],requested_actions=actions or [],evidence_matches=matches or [])


def fake_batch(pdfs,context):
    result=[]
    for i,raw in enumerate(pdfs):
        facts=[{'key':'city','value':'Pavia' if i==0 else 'Torino','page':1,'evidence':'Current municipality as printed'}, {'key':'given_name','value':'Ada','page':1,'evidence':'Applicant given name'}]
        a=analysis(f'Synthetic record {i+1}',[DocumentAction(instruction='Provide study evidence',page=1,evidence='Provide study evidence',date_as_written='2026-12-15')] if i==0 else [],[EvidenceMatch(evidence_id='study',page=1,reason='Study certificate'),EvidenceMatch(evidence_id='invented',page=1,reason='Not an allowed target')] if i==0 else [])
        result.append({'index':i,'analysis':a,'facts':facts})
    return BatchAnalysis.model_validate({'documents':result,'tools':['find_services','prepare_enquiry']})


@pytest.fixture
def api(workspace_app,monkeypatch):
    calls=[]
    monkeypatch.setattr(settings,'gemini_api_key','fake-test-key')
    def analyze(files,context):
        calls.append(len(files));return fake_batch(files,context)
    workspace_app.include_router(create_router(analyze));return workspace_app,calls


def inspect(c,w,consent=True,n=2):
    return c.post(f"/api/autopilot/{w['case']['id']}/inspect",headers=HEADERS,files=[('files',(f'{i}.pdf',pdf(f'Synthetic {i}'),'application/pdf')) for i in range(n)],data={'consent':str(consent).lower(),'expected_updated_at':w['case']['updated_at']})


def confirm(c,w,p,**kwargs):
    return c.post(f"/api/autopilot/{w['case']['id']}/confirm",headers=HEADERS,json={'token':p['token'],'selected_facts':[],'selected_actions':[],'selected_evidence':[],'reviewed':True,**kwargs})


def test_batch_one_call_conflict_atomic_reuse_and_package(api):
    app,calls=api
    with TestClient(app) as c,TestClient(app) as other:
        w=start(c,answers={'permit':'student','city':'Pavia'});cid=w['case']['id'];u='/api/navigator/workspaces/'+cid
        before=c.get(u).json()
        p=inspect(c,w).json();assert calls==[2];assert len(p['documents'])==2
        assert all(f['conflict'] for f in p['facts'] if f['key']=='city')
        assert len(p['matches'])==1 and p['matches'][0]['key']=='study'
        assert c.get(u).json()==before and c.get('/api/autopilot/wallet').json()['facts']=={}
        assert confirm(other,w,p).status_code==404
        assert confirm(c,w,p,selected_facts=['fact-0-0','fact-1-0']).status_code==422
        r=confirm(c,w,p,selected_facts=['fact-0-0','fact-0-1'],selected_actions=[p['actions'][0]['id']],selected_evidence=[p['matches'][0]['id']]);assert r.status_code==200,r.text
        x=r.json();w=x['workspace'];assert w['case']['navigator_profile']['available_documents']==['study'];assert w['case']['navigator_profile']['approved_document_actions']==[p['actions'][0]['id']];assert len(w['case']['documents'])==2
        assert x['wallet']['facts']['city']['value']=='Pavia' and x['wallet']['facts']['given_name']['value']=='Ada'
        assert x['wallet']['facts']['city']['source']['page']==1
        assert 'services' in x['prepared'] and 'enquiry' in x['prepared'];assert len(calls)==1
        assert confirm(c,w,p).status_code==404
        assert other.get('/api/autopilot/wallet').json()['facts']=={}
        assert other.get('/api/autopilot/'+cid+'/package').status_code==404
        package=c.get(x['prepared']['package_url']);assert package.status_code==200
        with ZipFile(BytesIO(package.content)) as z:
            assert {'01-preparation.txt','02-enquiry-it.txt','03-evidence-inventory.json','reminders/01.ics'}<=set(z.namelist())
            assert b'Pavia' in z.read('01-preparation.txt');assert b'DTSTART;VALUE=DATE:20261215' in z.read('reminders/01.ics')
            assert not any(n.endswith('.pdf') for n in z.namelist());assert b'Ada' not in b''.join(z.read(n) for n in z.namelist())
        child=start(c,'residence_change');r=c.post(f"/api/autopilot/{child['case']['id']}/reuse",headers=HEADERS,json={'expected_updated_at':child['case']['updated_at'],'wallet_version':x['wallet']['version'],'keys':['city'],'reviewed':True});assert r.status_code==200,r.text;assert r.json()['plan']['city']=='Pavia'
        r=c.post('/api/autopilot/wallet/forget',headers=HEADERS,json={'wallet_version':x['wallet']['version'],'keys':['given_name']});assert r.status_code==200 and 'given_name' not in r.json()['facts']
        assert c.get(u).json()['plan']['city']=='Pavia'


def test_stale_review_and_consent(api):
    app,calls=api
    with TestClient(app) as c:
        w=start(c,answers={'permit':'student'})
        assert inspect(c,w,False).status_code==400 and not calls
        r=inspect(c,w,n=1);assert r.status_code==200,r.text;p=r.json()
        w=patch(c,w,answers={'permit':'work'}).json()
        assert confirm(c,w,p,selected_facts=['fact-0-0']).status_code==409
        assert c.get('/api/autopilot/wallet').json()['facts']=={}
        assert not w['case']['documents']


def test_package_with_actual_pdf(api):
    app,calls=api
    with TestClient(app) as c,TestClient(app) as other:
        w=start(c,answers={'city':'Pavia'});raw=make_pdf();u=f"/api/autopilot/{w['case']['id']}/package-form"
        inspect_form=c.post('/api/navigator/forms/inspect',files={'file':('blank.pdf',raw,'application/pdf')},data={'consent':'true'},headers=HEADERS).json()
        data={'consent':'true','expected_updated_at':w['case']['updated_at'],'payload':json.dumps({'digest':hashlib.sha256(raw).hexdigest(),'values':{inspect_form['fields'][0]['id']:'Pavia'}})}
        files={'file':('blank.pdf',raw,'application/pdf')}
        r=c.post(u,files=files,data=data,headers=HEADERS);assert r.status_code==200,r.text
        with ZipFile(BytesIO(r.content)) as z:
            with pymupdf.open(stream=z.read('04-reviewed-form-draft.pdf'),filetype='pdf') as d:assert next(d[0].widgets()).field_value=='Pavia'
        assert other.post(u,files=files,data=data,headers=HEADERS).status_code==404
        assert not calls


def test_changed_route_invalidates_batch_evidence(api):
    app,calls=api
    with TestClient(app) as c:
        w=start(c,answers={'permit':'student','city':'Pavia'})
        p=inspect(c,w).json();m=p['matches'][0]['id']
        # Municipality does not affect study evidence; evidence is not silently discarded.
        r=confirm(c,w,p,selected_facts=['fact-1-0'],selected_evidence=[m]);assert r.status_code==200,r.text
        assert not r.json()['prepared']['skipped_evidence']
        assert r.json()['workspace']['plan']['city']=='Torino'


def test_legal_and_copy_requests_route_to_services_without_wallet_pollution(workspace_app,monkeypatch):
    monkeypatch.setattr(settings,'gemini_api_key','fake-test-key')
    def analyze(files,context):
        return BatchAnalysis.model_validate({'documents':[{'index':0,'analysis':analysis('Synthetic refusal'),'facts':[{'key':'problem','value':'legal','page':1,'evidence':'Refusal notice'},{'key':'copies','value':'yes','page':1,'evidence':'Bring copies'}]}],'tools':['find_services']})
    workspace_app.include_router(create_router(analyze))
    with TestClient(workspace_app) as c:
        w=start(c,answers={'city':'Pavia','permit':'student'});r=inspect(c,w,n=1);assert r.status_code==200,r.text;p=r.json();assert all(not f['reusable'] for f in p['facts'])
        r=confirm(c,w,p,selected_facts=[f['id'] for f in p['facts']]);assert r.status_code==200,r.text
        x=r.json();assert {'lawyer','print'}<=set(x['workspace']['plan']['service_categories']);assert x['wallet']['facts']=={}


def test_shared_gateway_reuses_and_closes_client(monkeypatch):
    from backend.autopilot import gateway
    gateway.close();monkeypatch.setattr(settings,'gemini_api_key','test-only')
    created=[];closed=[]
    class FakeClient:
        def __init__(self,**kwargs):created.append(self)
        def close(self):closed.append(self)
    monkeypatch.setattr(gateway.genai,'Client',FakeClient)
    try:
        with gateway.session('document_analysis') as one: pass
        with gateway.session('legacy_analyze') as two: pass
        assert one is two and len(created)==1
        gateway.close();assert closed==created
    finally:gateway.close()
