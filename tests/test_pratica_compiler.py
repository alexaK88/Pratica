from fastapi.testclient import TestClient
from backend.core.navigator_models import NavigatorAnswers, NavigatorProfile
from backend.navigator.plans import build_plan
from backend.navigator.compiler import compile_route
from backend.services.document_service import document_service
from backend.agents.document_agent import document_agent
from backend.core.document_models import DocumentAnalysis, EvidenceMatch
from backend.storage import database
from backend.core.session_context import current_owner
from test_pratica_workspace import app, start, patch, HEADERS, make_pdf
import sqlite3
import pytest


def nodes(graph): return {n['id']:n for n in graph['nodes']}
def url(w,suffix=''): return '/api/navigator/workspaces/'+w['case']['id']+suffix

def test_root_prerequisites_and_parallel_frontier(app):
    with TestClient(app) as c:
        w=start(c,answers={'permit':'student','city':'Torino','housing':'hosted'})
        g=w['compiler']; n=nodes(g)
        assert n['step:permit-submit']['status']=='blocked'
        assert {'step:permit-channel','evidence:study','step:housing-review'}<=set(n['step:permit-submit']['blockers'])
        assert {'step:permit-channel','step:housing-review','evidence:study'}<=set(g['ready_ids'])
        w=patch(c,w,step_id='permit-submit',checked=True).json()
        assert nodes(w['compiler'])['step:permit-submit']['status']=='blocked'
        assert next(t for t in w['case']['tasks'] if t['id']=='permit-submit')['status']=='blocked'
        for item in w['plan']['documents']:
            w=patch(c,w,document_id=item['id'],checked=True).json()
        for step in ['permit-channel','permit-prepare','housing-review']:
            w=patch(c,w,step_id=step,checked=True).json()
        assert nodes(w['compiler'])['step:permit-submit']['status']=='addressed'
        assert 'step:permit-appointment' in w['compiler']['ready_ids']
        w=patch(c,w,document_id='study',checked=False).json()
        assert nodes(w['compiler'])['step:permit-appointment']['status']=='blocked'
        assert nodes(w['compiler'])['step:permit-appointment']['blockers']==['evidence:study']


def test_preview_is_read_only_and_diff_matches_apply(app):
    with TestClient(app) as c,TestClient(app) as other:
        w=start(c,'residence_change',{'registration':'no','city':'Torino'})
        w=patch(c,w,step_id='res-eligibility',checked=True).json()
        body={'expected_updated_at':w['case']['updated_at'],'answers':{'registration':'yes','city':'Torino'}}
        r=c.post(url(w,'/simulate'),json=body,headers=HEADERS);assert r.status_code==200,r.text
        preview=r.json();diff=preview['comparison']
        assert 'registry' in diff['services_removed']
        assert 'Try the online residence-change service' in diff['added']
        assert 'Check which registration channel applies' in diff['review_reset']
        assert c.get(url(w)).json()==w
        assert other.post(url(w,'/simulate'),json=body,headers=HEADERS).status_code==404
        assert c.post(url(w,'/simulate'),json=body).status_code==403
        result=patch(c,w,answers=body['answers']).json()
        assert result['compiler']==preview['compiler']
        assert c.post(url(w,'/simulate'),json=body,headers=HEADERS).status_code==409


def test_related_workspaces_atomic_owner_scoped_and_progress(app):
    with TestClient(app) as c,TestClient(app) as other:
        w=start(c,answers={'permit':'student','housing':'hosted','city':'Torino'})
        def link(client,w): return client.post(url(w,'/related-hospitality'),headers=HEADERS,json={'expected_updated_at':w['case']['updated_at']})
        assert link(other,w).status_code==404
        r=link(c,w);assert r.status_code==200,r.text
        info=r.json();parent=info['workspace'];cid=info['related_case_id']
        child=c.get('/api/navigator/workspaces/'+cid).json()
        assert child['plan']['city']=='Torino';assert child['case']['navigator_profile']['answers']['guest']==''
        assert child['parent_case']['id']==parent['case']['id']
        assert link(c,parent).json()['related_case_id']==cid
        assert len(parent['related_cases'])==1
        assert link(c,w).status_code==409
        assert other.get('/api/navigator/workspaces/'+cid).status_code==404
        child=patch(c,child,document_id='host-id',checked=True).json()
        new_parent=c.get(url(parent)).json();assert new_parent['related_cases'][0]['reviewed']==1
        assert 'housing' not in new_parent['case']['navigator_profile']['available_documents']
        assert link(c,start(c,'hospitality')).status_code==422
        new_parent=patch(c,new_parent,answers={'city':'Pavia','permit':'student','housing':'hosted'}).json()
        assert not new_parent['related_cases'][0]['same_city']
        updated=link(c,new_parent).json();assert updated['related_case_id']!=cid
        assert len(updated['workspace']['related_cases'])==2


def test_evidence_matching_and_stale_target_guard(app,monkeypatch):
    def analyze(pdf_bytes,case):
        return DocumentAnalysis(document_type='synthetic certificate',title='Synthetic study evidence',language='en',summary='Example',fields=[],missing_information=[],warnings=[],evidence_matches=[EvidenceMatch(evidence_id='study',page=1,reason='Study certificate',requirement_fingerprint='f'*64),EvidenceMatch(evidence_id='invented',page=1,reason='Invented')])
    monkeypatch.setattr(document_agent,'analyze',analyze)
    with TestClient(app) as c,TestClient(app) as other:
        w=start(c,answers={'permit':'student','city':'Pavia'})
        cid=w['case']['id']
        with sqlite3.connect(database.DB_PATH) as db: uid=db.execute('SELECT owner_id FROM cases WHERE id=?',(cid,)).fetchone()[0]
        token=current_owner.set(uid)
        try: document_service.analyze_document(cid,make_pdf())
        finally: current_owner.reset(token)
        w=c.get(url(w)).json();proposals=w['plan']['evidence_proposals'];assert len(proposals)==1
        proposal=proposals[0];assert not proposal['approved'];assert 'study' not in w['case']['navigator_profile']['available_documents']
        assert patch(other,w,evidence_proposal_id=proposal['id'],checked=True).status_code==404
        w=patch(c,w,evidence_proposal_id=proposal['id'],checked=True).json()
        assert w['plan']['evidence_proposals'][0]['approved']
        assert 'evidence:study' in w['compiler']['addressed_ids']
        assert w['case']['navigator_profile']['evidence_bindings']['study']==proposal['id']
        w=patch(c,w,document_id='study',checked=False).json();assert not w['case']['navigator_profile']['evidence_bindings'];assert not w['plan']['evidence_proposals'][0]['approved']
        w=patch(c,w,evidence_proposal_id=proposal['id'],checked=True).json()
        w=patch(c,w,answers={'permit':'work','city':'Pavia'}).json()
        assert not w['plan']['evidence_proposals'];assert not w['case']['navigator_profile']['evidence_bindings'];assert 'study' not in w['case']['navigator_profile']['available_documents']
        assert patch(c,w,evidence_proposal_id=proposal['id'],checked=True).status_code==422


def test_graph_all_starter_branches():
    from itertools import product
    # 3 procedures, every relevant choice combination and a few support settings.
    for goal, combinations in [('residence_permit_renewal',({'permit':p,'housing':h} for p,h in product(['','student','work','family','other'],['','rent','hosted','unresolved']))),('hospitality',({'guest':v} for v in ['','non_eu','eu','unsure'])),('residence_change',({'registration':v} for v in ['','yes','no','unsure']))]:
        for answers in combinations:
            profile=NavigatorProfile(goal=goal,answers=NavigatorAnswers(city='Torino',**answers))
            plan=build_plan(goal,**profile.answers.model_dump());g=compile_route(plan,profile)
            ids=set(nodes(g));assert len(ids)==len(g['nodes'])
            assert set(g['ready_ids'])|set(g['blocked_ids'])|set(g['addressed_ids'])==ids
            assert all(set(n['blockers'])<=set(g['ready_ids']) for n in g['nodes'] if n['status']=='blocked')
            assert all(not n['blockers'] for n in g['nodes'] if n['status']!='blocked')
