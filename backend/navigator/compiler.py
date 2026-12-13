"""Compile preparation routes into a dependency DAG, not a legal eligibility test.

Dependencies express suggested preparation order only. All evidence availability and
step reviews are user-reported. No node certifies compliance or official acceptance.
"""
from collections import defaultdict
import hashlib
import json

VERSION = 'prep-graph-v1'

# Step dependencies are scoped to the curated starter routes. Missing optional
# nodes are ignored; unverified housing evidence is never treated as accepted.
DEPENDENCIES = {
    'permit-prepare': ['permit-channel'],
    'housing-review': [],
    'permit-submit': ['permit-channel', 'permit-prepare', 'housing-review'],
    'permit-appointment': ['permit-submit'],
    'host-form': [],
    'host-authority': [],
    'host-submit': ['host-form', 'host-authority'],
    'res-docs': [],
    'res-submit': ['res-online', 'res-eligibility', 'res-docs'],
}
SUBMISSIONS = {'permit-submit','host-submit','res-submit'}


def compile_route(plan, profile):
    nodes = {}
    reviewed = set(profile.reviewed_steps)
    available = set(profile.available_documents)
    def add(id, title, kind, done, dependencies=(), **extra):
        if id in nodes:
            raise ValueError(f'Duplicate preparation node: {id}')
        nodes[id] = dict(id=id,title=title,kind=kind,reported=done,dependencies=list(dependencies),**extra)
    steps = {s['id']:s for s in plan['steps']}
    for d in plan['documents']:
        service = 'university' if d['id']=='study' else None
        add('evidence:'+d['id'],d['title'],'evidence',d['id'] in available,
            detail=d['detail'],reference_id=d['id'],service=service,
            action={'label':'Official instructions','url':d['source']} if d.get('source') else None)
    for q in plan['questions']:
        add('question:'+q['id'],q['title'],'question',False,detail='Answer to narrow the preparation route. Other work can continue.',reference_id=q['id'],service=None,action=None)
    for s in plan['steps']:
        key=s['id']
        deps=['step:'+x for x in DEPENDENCIES.get(key,[]) if x in steps]
        if key in SUBMISSIONS:
            deps += ['evidence:'+d['id'] for d in plan['documents'] if d['id']!='housing']
            # Housing is explicitly a candidate, not an accepted substitute.
            if key=='permit-submit' and 'question:permit' in nodes: deps.append('question:permit')
            if key=='host-submit' and 'question:guest' in nodes: deps.append('question:guest')
            if key=='res-submit' and 'question:registration' in nodes: deps.append('question:registration')
        add('step:'+key,s['title'],'step',key in reviewed,deps,detail=s['detail'],reference_id=key,service=s.get('service'),action=s.get('action'),actor=s.get('actor','You'))
    # Resolve transitively, so marking a downstream step reviewed does not
    # hide unresolved prerequisites. Fail closed if a malformed graph appears.
    memo={}; visiting=set()
    def state(key):
        if key in memo: return memo[key]
        if key in visiting or key not in nodes: raise ValueError('Invalid preparation dependency graph.')
        visiting.add(key)
        n=nodes[key]; blockers=set()
        for dep in n['dependencies']:
            status, roots=state(dep)
            if status!='addressed': blockers.update(roots)
        if blockers: status='blocked'; roots=blockers
        elif n['reported']: status='addressed'; roots=set()
        else: status='ready'; roots={key}
        visiting.remove(key);memo[key]=(status,roots);return memo[key]
    impacts=defaultdict(set)
    for key,n in nodes.items():
        status,roots=state(key);n['status']=status;n['blockers']=sorted(roots) if status=='blocked' else []
        for root in n['blockers']: impacts[root].add(key)
    for key,n in nodes.items(): n['unlocks']=len(impacts[key])
    # Explicit reviewed notice requests first, then time-sensitive hospitality
    # preparation, then work with the highest downstream impact. Questions
    # never prevent the rest of the ready frontier from being shown.
    def priority(n):
        urgent=n['reference_id'].startswith('doc-') and n['kind']=='step'
        host=n['reference_id'] in {'host-form','host-authority'} and n['kind']=='step'
        return (not urgent,not host,-n['unlocks'],n['kind']=='question',n['kind']=='evidence',n['id'])
    ready=sorted((n for n in nodes.values() if n['status']=='ready'),key=priority)
    # Keep one high-value clarification visible, after a concrete action.
    question=next((n for n in ready if n['kind']=='question' and n['unlocks']>0),None)
    if question and ready.index(question)>1:
        ready.remove(question);ready.insert(1,question)
    blocked=[n for n in nodes.values() if n['status']=='blocked']
    addressed=[n for n in nodes.values() if n['status']=='addressed']
    return {'version':VERSION,'nodes':list(nodes.values()),'ready_ids':[n['id'] for n in ready],
            'blocked_ids':[n['id'] for n in blocked],'addressed_ids':[n['id'] for n in addressed],
            'submission_ids':['step:'+s for s in steps if s in SUBMISSIONS],
            'notice':'Preparation dependencies only. Availability and review are user-reported; this is not a legal or submission-readiness determination.'}


def compare_routes(before, after, before_plan, after_plan):
    a={n['id']:n for n in before['nodes']}; b={n['id']:n for n in after['nodes']}
    # Changed titles/details count as changed requirements, not removed chores.
    return {'added':[n['title'] for k,n in b.items() if k not in a and n['kind']!='question'],
            'removed':[n['title'] for k,n in a.items() if k not in b and n['kind']!='question'],
            'changed':[n['title'] for k,n in b.items() if k in a and any(n.get(field)!=a[k].get(field) for field in ('title','detail','dependencies','action','service','actor')) and n['kind']!='question'],
            'review_reset':[n['title'] for k,n in a.items() if n['reported'] and (k not in b or not b[k]['reported'])],
            'services_added':[s for s in after_plan['service_categories'] if s not in before_plan['service_categories']],
            'services_removed':[s for s in before_plan['service_categories'] if s not in after_plan['service_categories']],
            'ready_before':len(before['ready_ids']),'ready_after':len(after['ready_ids']),
            'blocked_before':len(before['blocked_ids']),'blocked_after':len(after['blocked_ids'])}


def evidence_fingerprint(plan, doc):
    """Version a candidate evidence target; never reuse it under changed requirements."""
    payload={'goal':plan['goal'],'doc':doc,'city':plan['city'].casefold() if doc['id'] in {'housing','address','res-address'} else ''}
    return hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
