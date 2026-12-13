"""Deterministic, persistent route workspace. No LLM is required to start or update it."""
from datetime import datetime
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response
from .reminders import written_date, calendar_file
from pydantic import BaseModel, ConfigDict, Field
from backend.core.models import (AdministrativeCase, AdministrativeTask, CaseStatus, ProcedureType, TaskStatus, OfficialSource)
from backend.core.navigator_models import Goal, NavigatorAnswers, NavigatorProfile
from backend.core.session_context import current_owner
from backend.storage import database
from .plans import build_plan
from .compiler import compile_route, compare_routes, evidence_fingerprint
from .journey import build_journey
from backend.education.knowledge import build_learning
from backend.education.explain import ExplainRequest, explain
from backend.core.config import settings
from google.genai.errors import APIError
from httpx import RequestError
import hashlib

class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid')

class Start(Strict):
    goal: Goal
    answers: NavigatorAnswers = Field(default_factory=NavigatorAnswers)

class Change(Strict):
    expected_updated_at: datetime
    answers: NavigatorAnswers | None = None
    step_id: str | None = Field(default=None,max_length=80)
    document_id: str | None = Field(default=None,max_length=80)
    proposal_id: str | None = Field(default=None,max_length=80)
    evidence_proposal_id: str | None = Field(default=None,max_length=100)
    checked: bool | None = None


def proposals(case):
    return [{'id':f'doc-{report.id}-{i}', 'instruction':action.instruction, 'page':action.page, 'evidence':action.evidence, 'date_as_written':action.date_as_written, 'title':report.analysis.title, 'reminder_date':day.isoformat() if (day:=written_date(action.date_as_written)) else None} for report in case.documents for i,action in enumerate(report.analysis.requested_actions)]


def route(profile, case=None):
    plan=build_plan(profile.goal, **profile.answers.model_dump())
    plan['document_proposals']=proposals(case) if case is not None else []
    targets={d['id']:d for d in plan['documents']}
    plan['evidence_proposals']=[]
    if case is not None:
        for report in case.documents:
            for i,match in enumerate(report.analysis.evidence_matches):
                target=targets.get(match.evidence_id)
                if target and match.requirement_fingerprint==evidence_fingerprint(plan,target):
                    id=f'evidence-{report.id}-{i}'
                    plan['evidence_proposals'].append({'id':id,'document_id':match.evidence_id,'title':target['title'],'report_title':report.analysis.title,'page':match.page,'reason':match.reason,'approved':profile.evidence_bindings.get(match.evidence_id)==id})
    # Uploaded letters are user evidence, never verified legal rules. Approved requests
    # are prioritized without turning dates in a document into legal deadlines.
    extra=[{'id':a['id'],'title':a['instruction'],'detail':f"User-reviewed document request, page {a['page']}. Verify against the original: {a['evidence']}"+(f" · Date as written: {a['date_as_written']} (not a calculated deadline)." if a['date_as_written'] else ''),'actor':'You','service':None,'action':None} for a in plan['document_proposals'] if a['id'] in profile.approved_document_actions]
    plan['steps']=extra+plan['steps']
    return plan


def retain_unchanged(old, new, ids):
    before={entry['id']:entry for entry in old}
    after={entry['id']:entry for entry in new}
    return [key for key in ids if key in before and before[key]==after.get(key)]


def sync(case):
    profile=case.navigator_profile
    plan=route(profile,case)
    case.municipality=profile.answers.city or 'Unspecified'
    case.procedure=ProcedureType(profile.goal)
    case.status=CaseStatus.NEEDS_REVIEW
    case.situation=plan['title'] + '. ' + '; '.join(f'{k}: {v}' for k,v in profile.answers.model_dump().items() if v)
    case.analysis_notes=list(plan['warnings'])
    case.clarification_questions=[]
    # IDs stable across edits, so correspondence and handover use the same case.
    links={}
    for s in plan['steps']:
        if s['action']:
            url=s['action']['url']; links[url]=s['action']['label']
    for d in plan['documents']:
        if d.get('source'): links.setdefault(d['source'],d['title']+' — source')
    def source_id(url): return 'nav-'+hashlib.sha256(url.encode()).hexdigest()[:16]
    case.sources=[OfficialSource(id=source_id(url),title=title,authority='Official reference',url=url,jurisdiction='Confirm applicable jurisdiction',evidence_status='indexed',limitations=['Curated starter reference; applicability and current local requirements require confirmation.']) for url,title in links.items()]
    graph=compile_route(plan,profile)
    by_id={n['reference_id']:n for n in graph['nodes'] if n['kind']=='step'}
    statuses={'addressed':TaskStatus.COMPLETED,'ready':TaskStatus.PENDING,'blocked':TaskStatus.BLOCKED}
    case.tasks=[AdministrativeTask(id=s['id'],title=s['title'],description=s['detail'],status=statuses[by_id[s['id']]['status']],dependencies=[dep[5:] for dep in by_id[s['id']]['dependencies'] if dep.startswith('step:')],source_ids=[source_id(s['action']['url'])] if s['action'] else [],requires_human_review=True) for s in plan['steps']]
    return case


def update_answers(case, answers):
    profile=case.navigator_profile
    old=route(profile,case)
    old_city=profile.answers.city
    profile.answers=answers
    new=route(profile,case)
    profile.reviewed_steps=retain_unchanged(old['steps'],new['steps'],profile.reviewed_steps)
    profile.available_documents=retain_unchanged(old['documents'],new['documents'],profile.available_documents)
    if old_city.casefold()!=profile.answers.city.casefold():
        local_ids={s['id'] for s in new['steps'] if s.get('service') or s['id'].startswith(('res-','host-','housing-'))}
        profile.reviewed_steps=[key for key in profile.reviewed_steps if key not in local_ids]
        profile.available_documents=[key for key in profile.available_documents if key not in {'housing','address','res-address'}]
    valid_proposals={p['id'] for p in new['evidence_proposals']}
    for key,value in list(profile.evidence_bindings.items()):
        if value not in valid_proposals or key not in profile.available_documents:
            profile.evidence_bindings.pop(key)
            if key in profile.available_documents: profile.available_documents.remove(key)


class LinkRequest(Strict):
    expected_updated_at: datetime


class Simulation(Strict):
    expected_updated_at: datetime
    answers: NavigatorAnswers


def result(case):
    profile=case.navigator_profile
    plan=route(profile,case)
    # A reviewed step records user progress, not successful submission or legal compliance.
    remaining=[s for s in plan['steps'] if s['id'] not in profile.reviewed_steps]
    related=[]
    for id in profile.related_case_ids:
        other=database.get_case(id)
        if other and other.navigator_profile:
            op=other.navigator_profile
            other_plan=route(op,other)
            other_graph=compile_route(other_plan,op)
            related.append({'id':other.id,'title':other_plan['title'],'city':other_plan['city'],'reviewed':len(other_graph['addressed_ids']),'total':len(other_graph['nodes']),'same_city':op.answers.city.casefold()==profile.answers.city.casefold()})
    parent=database.get_case(profile.parent_case_id) if profile.parent_case_id else None
    parent_info={'id':parent.id,'title':route(parent.navigator_profile,parent)['title']} if parent and parent.navigator_profile else None
    graph=compile_route(plan,profile)
    return {'case':case.model_dump(mode='json'),'plan':plan,'next_step_id':remaining[0]['id'] if remaining else None,'compiler':graph,'related_cases':related,'parent_case':parent_info,'journey':build_journey(plan,profile,graph),'learning':build_learning(plan,graph,profile)}


def create_workspace_router(enabled,owner_context):
    router=APIRouter(prefix='/api/navigator/workspaces',tags=['Navigator workspace'])
    def check(request):
        uid=request.scope.get('session',{}).get('owner_id')
        if not enabled():
            raise HTTPException(503,'Navigator requires DEMO_MODE=true. Set it in .env and restart Uvicorn.')
        if not uid or uid=='local' or owner_context()!=uid:
            raise HTTPException(403,'Isolated demo session required.')
        if request.method!='GET' and request.headers.get('X-Pratica-Connect')!='1':
            raise HTTPException(403,'Same-origin application request required.')
    @router.post('',status_code=201)
    def start(body:Start,request:Request):
        check(request)
        case=AdministrativeCase(situation='Preparing administrative procedure.',municipality=body.answers.city or 'Unspecified',navigator_profile=NavigatorProfile(goal=body.goal,answers=body.answers))
        return result(database.save_case(sync(case)))
    @router.get('/{case_id}')
    def read(case_id:str,request:Request):
        check(request)
        case=database.get_case(case_id)
        if not case or not case.navigator_profile: raise HTTPException(404,'Navigator workspace not found.')
        return result(case)
    @router.post('/{case_id}/learn')
    def learn(case_id: str, body: ExplainRequest, request: Request):
        check(request)
        case=database.get_case(case_id)
        if not case or not case.navigator_profile:
            raise HTTPException(404,'Navigator workspace not found.')
        plan=route(case.navigator_profile,case)
        graph=compile_route(plan,case.navigator_profile)
        learning=build_learning(plan,graph,case.navigator_profile)
        note=learning['nodes' if body.kind=='node' else 'services'].get(body.target_id)
        if not note:
            raise HTTPException(404,'Learning topic not in the current route.')
        if not settings.gemini_api_key:
            raise HTTPException(503,'AI translation is not configured. The original explanation is available.')
        try:
            translated=explain(note,body.language)
        except TimeoutError:
            raise HTTPException(503,'AI busy. Try again later; the original explanation is available.') from None
        except (APIError, RequestError, ValueError, RuntimeError):
            raise HTTPException(502,'AI translation unavailable. Use the original explanation and source.') from None
        return {'language':body.language, 'translation':translated.model_dump(), 'notice':'AI-assisted translation; original explanation and sources remain available.'}
    @router.get('/{case_id}/reminders/{proposal_id}')
    def reminder(case_id:str, proposal_id:str, request:Request):
        check(request)
        case=database.get_case(case_id)
        if not case or not case.navigator_profile or proposal_id not in case.navigator_profile.approved_document_actions:
            raise HTTPException(404,'Reviewed document action not found.')
        proposal=next((p for p in proposals(case) if p['id']==proposal_id),None)
        day=written_date(proposal['date_as_written']) if proposal else None
        if not day or day.year>=9999:
            raise HTTPException(422,'No unambiguous complete date available.')
        return Response(calendar_file(case_id,proposal,day),media_type='text/calendar; charset=utf-8',headers={'Content-Disposition':'attachment; filename="pratica-reminder.ics"','Cache-Control':'no-store'})
    @router.post('/{case_id}/related-hospitality')
    def related_hospitality(case_id: str, body: LinkRequest, request: Request):
        check(request)
        def build(parent,lookup):
            profile=parent.navigator_profile
            if not profile or profile.goal!='residence_permit_renewal' or profile.answers.housing!='hosted':
                raise HTTPException(422,'A related hospitality route is available only for a hosted renewal case.')
            if parent.updated_at!=body.expected_updated_at:
                raise HTTPException(409,'Workspace changed. Refresh and retry.')
            for id in profile.related_case_ids:
                child=lookup(id)
                if child and child.navigator_profile and child.navigator_profile.goal=='hospitality' and child.navigator_profile.answers.city.casefold()==profile.answers.city.casefold():
                    return child,False
            if len(profile.related_case_ids)>=8:
                raise HTTPException(422,'Related workspace limit reached.')
            child_profile=NavigatorProfile(goal='hospitality',answers=NavigatorAnswers(city=profile.answers.city),parent_case_id=parent.id)
            child=sync(AdministrativeCase(situation='Preparing related hospitality procedure.',municipality=profile.answers.city or 'Unspecified',navigator_profile=child_profile))
            profile.related_case_ids.append(child.id)
            return child,True
        pair=database.create_linked_case(case_id,build)
        if not pair: raise HTTPException(404,'Navigator workspace not found.')
        parent,child=pair
        return {'workspace':result(parent),'related_case_id':child.id}
    @router.post('/{case_id}/simulate')
    def simulate(case_id: str, body: Simulation, request: Request):
        check(request)
        case=database.get_case(case_id)
        if not case or not case.navigator_profile: raise HTTPException(404,'Navigator workspace not found.')
        if case.updated_at!=body.expected_updated_at: raise HTTPException(409,'Workspace changed. Refresh and retry.')
        original=route(case.navigator_profile,case)
        graph=compile_route(original,case.navigator_profile)
        candidate=case.model_copy(deep=True)
        update_answers(candidate,body.answers)
        changed=route(candidate.navigator_profile,candidate)
        hypothetical=compile_route(changed,candidate.navigator_profile)
        return {'comparison':compare_routes(graph,hypothetical,original,changed),'compiler':hypothetical,'warnings':changed['warnings'],'answers':body.answers.model_dump()}
    @router.patch('/{case_id}')
    def change(case_id:str,body:Change,request:Request):
        check(request)
        if sum(v is not None for v in (body.answers,body.step_id,body.document_id,body.proposal_id,body.evidence_proposal_id))!=1 or ((body.step_id is not None or body.document_id is not None or body.proposal_id is not None or body.evidence_proposal_id is not None)!=(body.checked is not None)):
            raise HTTPException(422,'Send exactly one update.')
        def update(case):
            profile=case.navigator_profile
            if not profile: raise HTTPException(404,'Navigator workspace not found.')
            if case.updated_at!=body.expected_updated_at: raise HTTPException(409,'Workspace changed. Refresh and retry.')
            plan=route(profile,case)
            if body.answers is not None:
                update_answers(case,body.answers)
            elif body.evidence_proposal_id is not None:
                match=next((x for x in plan['evidence_proposals'] if x['id']==body.evidence_proposal_id),None)
                if not match: raise HTTPException(422,'Unknown or outdated evidence match.')
                key=match['document_id']
                if body.checked:
                    profile.evidence_bindings[key]=match['id']
                    if key not in profile.available_documents: profile.available_documents.append(key)
                elif profile.evidence_bindings.get(key)==match['id']:
                    profile.evidence_bindings.pop(key)
                    if key in profile.available_documents: profile.available_documents.remove(key)
            elif body.proposal_id is not None:
                key=body.proposal_id
                if key not in {a['id'] for a in proposals(case)}: raise HTTPException(422,'Unknown document proposal.')
                if body.checked and key not in profile.approved_document_actions:
                    if len(profile.approved_document_actions)>=20: raise HTTPException(422,'Document action limit reached.')
                    profile.approved_document_actions.append(key)
                elif not body.checked and key in profile.approved_document_actions:
                    profile.approved_document_actions.remove(key)
                    if key in profile.reviewed_steps: profile.reviewed_steps.remove(key)
            else:
                key=body.step_id or body.document_id
                group='steps' if body.step_id is not None else 'documents'
                items=profile.reviewed_steps if group=='steps' else profile.available_documents
                if key not in {x['id'] for x in plan[group]}: raise HTTPException(422,'Unknown item.')
                if body.checked and key not in items: items.append(key)
                elif not body.checked and key in items: items.remove(key)
                if group=='documents' and not body.checked: profile.evidence_bindings.pop(key,None)
            return sync(case)
        case=database.update_case(case_id,update)
        if not case: raise HTTPException(404,'Navigator workspace not found.')
        return result(case)
    return router


def install_workspace(app):
    from backend.core.config import settings
    app.include_router(create_workspace_router(lambda:settings.demo_mode,current_owner.get))
