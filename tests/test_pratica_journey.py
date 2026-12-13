from fastapi.testclient import TestClient
from backend.navigator.router import create_router
from backend.core.session_context import current_owner
from backend.core.config import settings
from backend.navigator import journey_geo
from test_pratica_workspace import app, start, patch, HEADERS
from test_pratica_autopilot import api, pdf, workspace_app
from backend.autopilot.photos import jpeg_dimensions,photo_pdf
from backend.services.document_service import DocumentValidationError,validate_pdf
import pymupdf
import pytest
import httpx


def test_journey_defers_submission_and_appointment(app):
    with TestClient(app) as c:
        w=start(c,answers={'city':'Pavia','permit':'student','copies':'yes','housing':'rent'})
        stops={s['id']:s for s in w['journey']['stops']}
        assert set(stops)=={'print','stamp','submit','photo','appointment'}
        assert not stops['print']['blockers'] and stops['submit']['blockers']
        assert stops['appointment']['stage']=='appointment'
        assert stops['submit']['after']==['print','stamp']
        assert w['journey']['online_first']
        # Every modeled preparation item is reported addressed, not legally verified.
        for d in w['plan']['documents']:
            w=patch(c,w,document_id=d['id'],checked=True).json()
        for key in ['permit-channel','permit-prepare']:
            w=patch(c,w,step_id=key,checked=True).json()
        s=next(x for x in w['journey']['stops'] if x['id']=='submit')
        assert not s['blockers']
        assert next(x for x in w['journey']['stops'] if x['id']=='appointment')['blockers']


def test_online_registration_avoids_registry_and_eu_host_route(app):
    with TestClient(app) as c:
        w=start(c,'residence_change',{'city':'Torino','registration':'yes'})
        assert not w['journey']['stops']
        assert w['journey']['online_first'][0]['title']=='Try the online residence-change service'
        w=start(c,'hospitality',{'city':'Torino','guest':'eu'})
        assert not w['journey']['stops']
        w=start(c,'residence_permit_renewal',{'city':'Pavia','permit':'work'})
        assert not w['journey']['stops']


def test_geocoding_requires_consent_and_same_origin(app,monkeypatch):
    app.include_router(create_router(lambda:True,current_owner.get))
    monkeypatch.setattr(settings,'geoapify_api_key','')
    monkeypatch.delenv('GEOAPIFY_API_KEY',raising=False)
    with TestClient(app) as c:
        url='/api/navigator/journey/geocode';body={'addresses':['Public office, Pavia, Italia'],'consent':True}
        assert c.post(url,json=body).status_code==403
        assert c.post(url,json={**body,'consent':False},headers=HEADERS).status_code==422
        assert c.post(url,json={**body,'addresses':['x'*401]},headers=HEADERS).status_code==422
        assert c.post(url,json={**body,'addresses':['test office']*5},headers=HEADERS).status_code==422
        r=c.post(url,json=body,headers=HEADERS);assert r.status_code==200 and r.json()['locations']=={}


def test_geocoding_uses_confident_buildings_only(monkeypatch):
    monkeypatch.setattr(settings,'geoapify_api_key','fake-key');monkeypatch.delenv('GEOAPIFY_API_KEY',raising=False);monkeypatch.setattr(journey_geo,'_calls',0)
    class MockClient:
        def __init__(self,**kw): pass
        def __enter__(self):return self
        def __exit__(self,*a):pass
        def get(self,url,params):
            assert url=='https://api.geoapify.com/v1/geocode/search' and params['filter']=='countrycode:it'
            p={'lat':45.18,'lon':9.15,'country_code':'it','result_type':'building' if params['text']=='Office A' else 'city','rank':{'confidence':.95}}
            return httpx.Response(200,json={'features':[{'properties':p}]},request=httpx.Request('GET',url))
    monkeypatch.setattr(journey_geo.httpx,'Client',MockClient)
    r=journey_geo.geocode_addresses(['Office A','Office B','Office A'])
    assert r['locations']=={'Office A':{'lat':45.18,'lon':9.15}}
    assert journey_geo._calls==2


def sample_photo():
    with pymupdf.open() as doc:
        page=doc.new_page(width=400,height=500);page.insert_text((40,60),'Synthetic example photo')
        return page.get_pixmap().tobytes('jpeg')


def test_photo_converts_to_one_page_and_preserves_shape():
    data=sample_photo();assert jpeg_dimensions(data)==(400,500)
    result=photo_pdf(data);assert validate_pdf(result)==1
    with pymupdf.open(stream=result,filetype='pdf') as doc:
        assert abs(doc[0].rect.width/doc[0].rect.height-.8)<.001
        assert len(doc[0].get_images())==1
    with pytest.raises(DocumentValidationError):photo_pdf(b'not a jpeg')


def test_photo_oversized_header_rejected_before_decode():
    with pytest.raises(DocumentValidationError,match='dimensions'):
        jpeg_dimensions(b'\xff\xd8\xff\xc0\x00\x08\x08\x27\x10\x27\x10\x01')


def test_photo_and_pdf_batch_one_call(api):
    app,calls=api
    with TestClient(app) as c:
        w=start(c,answers={'city':'Pavia','permit':'student'});u=f"/api/autopilot/{w['case']['id']}/inspect"
        fields={'consent':'true','expected_updated_at':w['case']['updated_at']}
        r=c.post(u,files=[('files',('photo.jpg',sample_photo(),'image/jpeg')),('files',('sample.pdf',pdf('Synthetic sample'),'application/pdf'))],data=fields,headers=HEADERS)
        assert r.status_code==200,r.text
        assert calls==[2] and len(r.json()['documents'])==2
        r=c.post(u,files=[('files',('bad.jpg',b'bad','image/jpeg'))],data=fields,headers=HEADERS)
        assert r.status_code==400 and calls==[2]
