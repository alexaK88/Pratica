"""Translate the current preparation graph into optional physical errands.

These are planning suggestions, not instructions to visit an office. A user
must confirm the visit is needed, the service is suitable, and access is possible.
"""


def build_journey(plan, profile, graph):
    nodes={n['reference_id']:n for n in graph['nodes'] if n['kind']=='step'}
    services={s['id']:s for s in plan['services']}
    stops=[]
    def add(id, category, title, detail, step=None, stage='errands', after=()):
        if category not in services: return
        n=nodes.get(step)
        if step and (not n or n['status']=='addressed'): return
        blockers=[x['title'] for x in graph['nodes'] if n and x['id'] in n['blockers']]
        stops.append({'id':id,'category':category,'title':title,'detail':detail,
                      'stage':stage,'after':list(after),'blockers':blockers,
                      'service':services[category]})
    a=profile.answers
    if a.copies=='yes' and plan['documents']:
        add('print','print','Print or copy documents','Bring the files or originals you need to copy. Skip if you have already made the copies.')
    if plan['goal']=='residence_permit_renewal' and a.permit=='student':
        if nodes.get('permit-submit',{}).get('status')!='addressed':
            add('stamp','stamp','Obtain a revenue stamp','Only if the official instructions require it and you do not already have it.')
        add('submit','post','Visit the eligible postal branch','Confirm Sportello Amico capability, required documents and access before travelling.','permit-submit',after=('print','stamp'))
        if nodes.get('permit-appointment',{}).get('status')!='addressed':
            add('photo','photo','Obtain appointment photographs','Only if needed for your appointment and not already available.',stage='appointment')
            add('appointment','questura','Attend the notified appointment','Use the address and date on your actual appointment notice, not the nearest police office.','permit-appointment',stage='appointment',after=('photo',))
    elif plan['goal']=='hospitality' and a.guest!='eu':
        add('host','questura','Deliver declaration if required','First confirm the host must attend in person and identify the competent local office.','host-submit',after=('print',))
    elif plan['goal']=='residence_change' and a.registration!='yes':
        add('registry','registry','Visit the municipal registry if necessary','Ask whether remote submission is possible first. Confirm the competent registry and access.','res-submit',after=('print',))
    online_first=[]
    for key in ('permit-channel','host-authority','housing-review','res-online','res-eligibility'):
        n=nodes.get(key)
        if n and n['status']!='addressed':
            online_first.append({'title':n['title'],'action':n['action']})
    return {'stops':stops,'online_first':online_first,
            'notice':'Plan only visits you actually need. Blocked steps and appointment-day visits are kept separate; this is not confirmation of readiness or appointment availability.'}
