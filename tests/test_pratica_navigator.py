from contextvars import ContextVar
import secrets
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from starlette.middleware.sessions import SessionMiddleware
from backend.navigator.router import create_router
from backend.navigator.plans import build_plan

def client():
    app=FastAPI();owner=ContextVar('owner',default='local')
    @app.middleware('http')
    async def session(request:Request,call_next):
        uid=request.session.setdefault('owner_id',secrets.token_urlsafe(24));token=owner.set(uid)
        try:return await call_next(request)
        finally:owner.reset(token)
    app.add_middleware(SessionMiddleware,secret_key='x'*64);app.include_router(create_router(lambda:True,owner.get));return TestClient(app)

def test_immediate_guidance_without_questions_or_city():
    for goal in ['hospitality','residence_change','residence_permit_renewal']:
        p=build_plan(goal);assert p['steps'] and p['questions'] and p['city']=='' and not p['services']
        assert all(s['action']['url'].startswith('https://') for s in p['steps'])

def test_student_and_housing_refinement():
    p=build_plan('residence_permit_renewal','Pavia',permit='student',housing='hosted');assert not p['questions'];assert 'post' in p['service_categories'];assert 'housing' in {x['id'] for x in p['documents']};assert 'study' in {x['id'] for x in p['documents']}
    assert 'post' not in build_plan('residence_permit_renewal','Pavia')['service_categories']
    assert 'patronato' in build_plan('residence_permit_renewal','Pavia',housing='unresolved')['service_categories']

def test_selective_human_and_print_services():
    p=build_plan('hospitality','Pavia');assert p['service_categories']==['questura']
    p=build_plan('hospitality','Pavia',problem='legal',copies='yes');assert p['service_categories']==['questura','print','lawyer'];assert all('nearby_url' in s for s in p['services']);assert any('time-sensitive' in x for x in p['warnings'])

def test_hospitality_applicability_and_jurisdiction():
    p=build_plan('hospitality','Torino',guest='non_eu');assert any('48 hours' in w for w in p['warnings']);assert any('commissariati' in x['detail'] for x in p['steps']);assert all(x['actor']=='Host' for x in p['steps'])
    p=build_plan('hospitality','Pavia',guest='eu');assert not p['documents'] and not any(x['id']=='host-submit' for x in p['steps'])

def test_residence_online_and_first_registration():
    p=build_plan('residence_change','Pavia',registration='yes');assert p['steps'][0]['id']=='res-online';assert 'registry' not in p['service_categories'];assert build_plan('residence_change','Pavia',registration='no')['steps'][0]['id']=='res-eligibility'

def test_routes_and_validation():
    with client() as c:
        assert c.get('/navigator').status_code==200
        assert c.get('/navigator/app.js').status_code==200
        assert c.get('/navigator/style.css').status_code==200
        assert c.get('/api/navigator/plan',params={'goal':'hospitality'}).status_code==200
        assert c.get('/api/navigator/plan',params={'goal':'unknown'}).status_code==422
        assert c.get('/api/navigator/plan',params={'goal':'hospitality','city':'Via test 22'}).status_code==422
        assert c.get('/api/navigator/plan',params={'goal':'hospitality','guest':'bad'}).status_code==422

def test_disabled_mode():
    app=FastAPI();app.include_router(create_router(lambda:False,lambda:'local'));assert TestClient(app).get('/navigator').status_code==503

def test_proximity_consent_and_mock(monkeypatch):
    import httpx
    from backend.navigator import nearby
    monkeypatch.setenv('GEOAPIFY_API_KEY','test-secret');monkeypatch.setattr(nearby,'_calls',0)
    real=httpx.Client
    def reply(req):
        assert req.url.params['bias']=='proximity:9.15,45.18'
        return httpx.Response(200,json={'features':[{'properties':{'name':'Farther','lat':45.20,'lon':9.15}},{'properties':{'name':'Closer','lat':45.181,'lon':9.15}}]})
    monkeypatch.setattr(nearby.httpx,'Client',lambda **kw:real(transport=httpx.MockTransport(reply),**kw))
    with client() as c:
        data={'category':'post','lat':45.18012,'lon':9.15001,'consent':True}
        assert c.post('/api/navigator/nearby',json=data).status_code==403
        assert c.post('/api/navigator/nearby',json={**data,'consent':False},headers={'X-Pratica-Connect':'1'}).status_code==422
        r=c.post('/api/navigator/nearby',json=data,headers={'X-Pratica-Connect':'1'});assert r.status_code==200;assert r.json()['places'][0]['name']=='Closer';assert 'test-secret' not in r.text
