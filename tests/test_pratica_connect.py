from pathlib import Path
from contextvars import ContextVar
import secrets
import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from starlette.middleware.sessions import SessionMiddleware
from backend.connect.router import create_router
from backend.connect.directory import services

HEADER={'X-Pratica-Connect':'1'}

@pytest.fixture
def app(tmp_path):
    context=ContextVar('owner',default='local')
    users={}
    app=FastAPI()
    @app.middleware('http')
    async def session(request:Request,call_next):
        owner=request.session.setdefault('owner_id',secrets.token_urlsafe(24))
        token=context.set(owner)
        # Synthetic cases, isolated in precisely the same way as production adapter.
        users.setdefault(owner,{'id':owner,'procedure':'hospitality','municipality':'Pavia','status':'needs_review','situation':'DO NOT SHARE','tasks':[{'title':'Confirm the submission method','status':'pending'}],'analysis_notes':['Verify local requirements'],'documents':['PRIVATE PDF']})
        try: return await call_next(request)
        finally: context.reset(token)
    app.add_middleware(SessionMiddleware,secret_key='x'*64)
    def get_case(cid):
        return users.get(context.get()) if cid==context.get() else None
    app.include_router(create_router(tmp_path/'connect.sqlite3',lambda:[users[context.get()]],get_case,lambda:True,context.get))
    return app


def new(client,**kwargs):
    cid=client.get('/api/connect/cases').json()[0]['id']
    preview=client.get('/api/connect/cases/'+cid+'/preview').json()
    payload={'preview_version':preview['preview_version'],'case_id':cid,'provider_id':'demo-law','question':'Please confirm the unresolved issue.','include_tasks':True,'include_notes':False,'consent':True,**kwargs}
    return client.post('/api/connect/consultations',json=payload,headers=HEADER)


def action(client,cid,name,review=''):
    return client.post(f'/api/connect/consultations/{cid}/action',json={'action':name,'review':review},headers=HEADER)


def claim(client,token):
    return client.post('/api/connect/claim',json={'token':token},headers=HEADER)


def test_two_browser_lifecycle(app):
    with TestClient(app) as user, TestClient(app) as professional, TestClient(app) as stranger:
        r=new(user); assert r.status_code==201
        d=r.json(); item=d['consultation']; cid=item['id']; token=d['invite_token']
        assert 'situation' not in item['snapshot'] and 'documents' not in item['snapshot'] and 'notes' not in item['snapshot']
        assert len(item['snapshot']['tasks'])==1
        assert token not in str(user.get('/api/connect/consultations').json())
        assert professional.get('/api/connect/consultations?role=professional').json()==[]
        assert action(stranger,cid,'accept').status_code==404
        assert claim(user,token).status_code==409
        assert claim(professional,token).status_code==200
        assert claim(stranger,token).status_code==404
        assert action(user,cid,'accept').status_code==403
        assert action(professional,cid,'review','Review before acceptance.').status_code==409
        assert action(professional,cid,'accept').json()['status']=='accepted'
        assert action(professional,cid,'review','Confirm instructions directly with the office.').json()['status']=='reviewed'
        assert user.get('/api/connect/consultations').json()[0]['review'].startswith('Confirm')
        assert action(professional,cid,'revoke').status_code==403
        assert action(user,cid,'revoke').json()['snapshot']=={}
        assert professional.get('/api/connect/consultations?role=professional').json()==[]
        assert action(professional,cid,'accept').status_code==404


def test_private_case_and_consent(app):
    with TestClient(app) as a,TestClient(app) as b:
        cid=a.get('/api/connect/cases').json()[0]['id']
        assert b.get('/api/connect/cases/'+cid+'/preview').status_code==404
        assert new(b,case_id=cid).status_code==404
        assert new(a,consent=False).status_code==422
        assert new(a,provider_id='bad').status_code==400
        assert new(a,preview_version='0'*64).status_code==409
        assert a.post('/api/connect/claim',json={'token':'x'*43}).status_code==403


def test_decline_and_revoke_unclaimed(app):
    with TestClient(app) as a,TestClient(app) as b:
        d=new(a).json(); cid=d['consultation']['id']
        assert claim(b,d['invite_token']).status_code==200
        assert action(b,cid,'decline').json()['status']=='declined'
        assert b.get('/api/connect/consultations?role=professional').json()==[]
        d=new(a).json(); action(a,d['consultation']['id'],'revoke')
        assert claim(b,d['invite_token']).status_code==404


def test_service_matching_and_assets(app):
    with TestClient(app) as client:
        r=client.get('/api/connect/services',params={'city':'Pavia','procedure':'hospitality'}).json()
        assert r[0]['id']=='questura' and r[0]['suggested']
        assert 'Pavia' in r[0]['search_url'] and 'api=1' in r[0]['search_url']
        assert client.get('/connect').status_code==200
        assert client.get('/connect/app.js').status_code==200
        assert client.get('/connect/style.css').status_code==200
        assert client.get('/api/connect/places',params={'city':'Pavia','category':'invalid'}).status_code==400


def test_disabled_mode(tmp_path):
    app=FastAPI();app.include_router(create_router(tmp_path/'db',lambda:[],lambda x:None,lambda:False,lambda:'local'))
    assert TestClient(app).get('/api/connect/providers').status_code==503


def test_persistent_store_and_invite_expiry(tmp_path):
    from backend.connect.store import ConnectStore,StoreError
    import sqlite3
    path=tmp_path/'db';a=ConnectStore(path)
    item,token=a.create('owner','demo-law','case',{'procedure':'hospitality'},'Question')
    b=ConnectStore(path);assert b.list('owner','personal')[0]['id']==item['id']
    with sqlite3.connect(path) as db:db.execute('UPDATE consultations SET invite_until=0')
    with pytest.raises(StoreError) as e:b.claim('reviewer',token)
    assert e.value.status==404


def test_local_directory_and_no_key_fallback(app, monkeypatch):
    monkeypatch.delenv('GEOAPIFY_API_KEY', raising=False)
    with TestClient(app) as c:
        data=c.get('/api/connect/services',params={'city':'Pavia','procedure':'hospitality'}).json()
        by_id={x['id']:x for x in data}
        assert by_id['print']['local_listings'] and by_id['post']['local_listings']
        assert 'source_url' in by_id['registry']['local_listings'][0]
        other=c.get('/api/connect/services',params={'city':'Torino','procedure':'hospitality'}).json()
        assert any(x['local_listings'] for x in other)
        assert all('Pavia' not in p['address'] for x in other for p in x['local_listings'])
        assert not next(x for x in other if x['id']=='questura')['local_listings']
        assert c.get('/api/connect/places',params={'city':'Pavia','category':'post'}).json()['status']=='unavailable'


def test_live_places_mocked(monkeypatch):
    from backend.connect import places
    import httpx
    real=httpx.Client
    monkeypatch.setenv('GEOAPIFY_API_KEY','fake-key-for-test')
    monkeypatch.setattr(places,'_calls',0)
    monkeypatch.setattr(places,'_cache',{})
    def respond(request):
        if 'geocode' in request.url.path:
            return httpx.Response(200,json={'features':[{'properties':{'country_code':'it','lat':45.18,'lon':9.15}}]})
        assert request.url.params['categories']=='service.post.office'
        return httpx.Response(200,json={'features':[{'properties':{'name':'Example mapped office','formatted':'Synthetic address','lat':45.18,'lon':9.15}}]})
    monkeypatch.setattr(places.httpx,'Client',lambda **kw:real(transport=httpx.MockTransport(respond),**kw))
    d=places.live_places('Pavia','post')
    assert d['status']=='ok' and len(d['places'])==1 and 'fake-key' not in str(d)
    assert places.live_places('Pavia','post')==d and places._calls==1
