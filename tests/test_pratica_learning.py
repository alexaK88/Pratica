"""Learning must explain the real route without changing it or leaking case data."""
from contextlib import contextmanager
from itertools import product
import json
from pathlib import Path
from types import SimpleNamespace
from fastapi.testclient import TestClient
from backend.core.config import settings
from backend.core.navigator_models import NavigatorProfile, NavigatorAnswers
from backend.core.release import VERSION, RELEASE_ID
from backend.education.knowledge import build_learning, TERMS
from backend.education import explain as explanation_module
from backend.education.explain import Explanation
from backend.navigator import workspace
from backend.navigator.plans import build_plan
from backend.navigator.compiler import compile_route
from test_pratica_workspace import app, start, patch, HEADERS  # noqa: F401


def test_catalog_covers_active_routes_and_sources():
    examples = [('residence_permit_renewal',{'permit':p,'housing':h}) for p,h in product(['','student','work','family','other'],['','rent','hosted','unresolved'])]
    examples += [('hospitality',{'guest':g}) for g in ['','non_eu','eu','unsure']]
    examples += [('residence_change',{'registration':r}) for r in ['','yes','no','unsure']]
    for goal,answers in examples:
        profile=NavigatorProfile(goal=goal,answers=NavigatorAnswers(city='Torino',copies='yes',problem='paperwork',**answers))
        plan=build_plan(goal,**profile.answers.model_dump())
        graph=compile_route(plan,profile)
        learn=build_learning(plan,graph,profile)
        assert set(learn['nodes'])=={n['id'] for n in graph['nodes']}
        assert set(learn['services'])=={s['id'] for s in plan['services']}
        for n in graph['nodes']:
            note=learn['nodes'][n['id']]
            assert note['why'] and note['avoid']
            assert note['waiting']==n['blockers']
            assert len(note['unlocks'])==n['unlocks']
            assert set(note['terms'])<=set(learn['glossary'])
            assert all(s['url'].startswith('https://') for s in note['sources'])
            if n['action']: assert n['action'] in note['sources']
        assert set(learn['glossary'])=={k for note in [*learn['nodes'].values(),*learn['services'].values()] for k in note['terms']}
    assert len(TERMS)==22


def test_learning_recalculates_but_does_not_mutate_case(app):
    with TestClient(app) as c:
        w=start(c,answers={'city':'Torino','permit':'student','housing':'hosted'})
        learn=w['learning'];assert 'ospitalita' in learn['glossary']
        note=learn['nodes']['step:permit-submit'];assert note['waiting'];assert 'Permit category: Study' in note['factors']
        url='/api/navigator/workspaces/'+w['case']['id']
        assert c.get(url).json()==w
        new=patch(c,w,answers={'city':'Torino','permit':'work','housing':'rent'}).json()
        assert 'evidence:study' not in new['learning']['nodes']
        assert 'step:housing-review' not in new['learning']['nodes']
        assert 'Permit category: Work' in new['learning']['nodes']['step:permit-channel']['factors']
        assert 'Torino' not in json.dumps(new['learning']['nodes']['step:permit-channel'])


def test_translation_is_opt_in_scoped_and_read_only(app,monkeypatch):
    calls=[]
    monkeypatch.setattr(settings,'gemini_api_key','synthetic-key')
    monkeypatch.setattr(workspace,'explain',lambda note,language:(calls.append((note,language)) or Explanation(why='Spiegazione di esempio',avoid='Verifica le istruzioni')))
    with TestClient(app) as a, TestClient(app) as b:
        w=start(a,answers={'city':'Torino','permit':'student'});url='/api/navigator/workspaces/'+w['case']['id'];learn=url+'/learn'
        assert not calls
        body={'kind':'node','target_id':'step:permit-channel','language':'it','consent':True}
        assert a.post(learn,json={**body,'consent':False},headers=HEADERS).status_code==422
        assert a.post(learn,json=body).status_code==403
        assert b.post(learn,json=body,headers=HEADERS).status_code==404
        assert a.post(learn,json={**body,'target_id':'step:unknown'},headers=HEADERS).status_code==404
        assert a.post(learn,json={**body,'language':'invented'},headers=HEADERS).status_code==422
        assert not calls
        r=a.post(learn,json=body,headers=HEADERS);assert r.status_code==200,r.text
        assert r.json()['translation']['why']=='Spiegazione di esempio';assert len(calls)==1
        assert a.get(url).json()==w
        r=a.post(learn,json={**body,'kind':'service','target_id':'post'},headers=HEADERS);assert r.status_code==200
        assert a.get(url).json()==w


def test_missing_ai_key_preserves_learning(app,monkeypatch):
    monkeypatch.setattr(settings,'gemini_api_key','')
    with TestClient(app) as c:
        w=start(c,'residence_change',{'registration':'yes'})
        assert w['learning']['nodes']['step:res-online']['why']
        r=c.post('/api/navigator/workspaces/'+w['case']['id']+'/learn',json={'kind':'node','target_id':'step:res-online','language':'it','consent':True},headers=HEADERS)
        assert r.status_code==503
        assert c.get('/api/navigator/workspaces/'+w['case']['id']).json()==w


def test_ai_payload_contains_only_two_curated_sentences(monkeypatch):
    requests=[]
    def generate_content(**kwargs):
        requests.append(kwargs);return SimpleNamespace(text='{"why":"Example","avoid":"Check"}')
    @contextmanager
    def fake_session(operation):
        assert operation=='learning_translation'
        yield SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
    monkeypatch.setattr(explanation_module,'session',fake_session)
    note={'why':'Public explanation','avoid':'Public warning','factors':['PRIVATE SENTINEL'],'unlocks':['PRIVATE SENTINEL'],'sources':[{'url':'PRIVATE SENTINEL'}]}
    assert explanation_module.explain(note,'it').why=='Example'
    assert len(requests)==1
    assert json.loads(requests[0]['contents'])=={'language':'Italian','why':'Public explanation','avoid':'Public warning'}


def test_translation_consumes_inference_budget(app,monkeypatch):
    # The fixture has already installed the middleware. Settings are read on requests.
    monkeypatch.setattr(settings,'gemini_api_key','synthetic-key')
    monkeypatch.setattr(settings,'demo_session_ai_budget',1)
    monkeypatch.setattr(workspace,'explain',lambda note,language:Explanation(why='Example',avoid='Check'))
    with TestClient(app) as c:
        w=start(c,'hospitality',{'guest':'non_eu'});url='/api/navigator/workspaces/'+w['case']['id']+'/learn'
        body={'kind':'node','target_id':'step:host-form','language':'it','consent':True}
        assert c.post(url,json=body,headers=HEADERS).status_code==200
        assert c.post(url,json=body,headers=HEADERS).status_code==429


def test_release_identity_matches_frontend():
    root=Path(__file__).resolve().parents[1]
    source=(root/'frontend/src/release.ts').read_text()
    assert f"RELEASE_VERSION='{VERSION}'" in source
    assert f"RELEASE_ID='{RELEASE_ID}'" in source


def test_service_reason_uses_actual_context_and_document_text_not_copied():
    profile=NavigatorProfile(goal='residence_permit_renewal',answers=NavigatorAnswers(city='Torino',permit='student',copies='yes',problem='legal'))
    plan=build_plan(profile.goal,**profile.answers.model_dump())
    plan['steps'].append({'id':'doc-synthetic-1','title':'PRIVATE DOCUMENT SENTINEL','detail':'PRIVATE DOCUMENT SENTINEL','actor':'You','service':None,'action':None})
    graph=compile_route(plan,profile)
    learning=build_learning(plan,graph,profile)
    assert 'Legal issue' in learning['services']['lawyer']['factors'][0]
    assert 'photocopies' in learning['services']['print']['factors'][0]
    note=learning['nodes']['step:doc-synthetic-1']
    assert 'PRIVATE DOCUMENT SENTINEL' not in json.dumps(note)
    assert not note['sources']


def test_health_includes_release_and_real_index_fingerprint(tmp_path,monkeypatch):
    from backend import main
    monkeypatch.setattr(main,'FRONTEND_DIST',tmp_path)
    initial=main.health_check()
    assert initial['release_id']==RELEASE_ID and initial['version']==VERSION
    assert initial['frontend_build'] is None
    (tmp_path/'index.html').write_text('<html>release test</html>')
    value=main.health_check()['frontend_build']
    assert len(value)==12
    (tmp_path/'index.html').write_text('<html>new build</html>')
    assert main.health_check()['frontend_build']!=value
