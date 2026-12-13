"""Small reviewed starter routes. These are preparation hints, not legal determinations."""
from backend.connect.directory import services, DIRECTORIES, maps_url

GOALS = {
    'residence_permit_renewal': 'Renew my residence permit',
    'hospitality': 'Declare hospitality',
    'residence_change': 'Register or change my address',
}
PORTAL = 'https://www.portaleimmigrazione.it/ITA/nuovaProcedura.html'
STUDENT = 'https://www.portaleimmigrazione.it/ITA/soggMotiviStudio39.html'
CHANNEL = 'https://www.portaleimmigrazione.it/immigrazionenet/ITA/tabellauffpostali.html'
FORMS = 'https://www.portaleimmigrazione.it/ImmigrazioneNET/ITA/documentazione.html'
POLICE = 'https://questure.poliziadistato.it/'
HOST = 'https://questure.poliziadistato.it/it/Lecce/articolo/117068e8e6c506f65036203455'
ANPR = 'https://www.anagrafenazionale.interno.it/'
ANPR_INFO = 'https://www.interno.gov.it/it/notizie/attivo-servizio-line-cambio-residenza-sul-portale-anagrafe-nazionale-popolazione-residente'
PAVIA = 'https://www.comune.pavia.it/servizi/cambiare-residenza'
PAVIA_APPT = 'https://www.comune.pavia.it/novita/avvisi/cambio-modalita-accesso-agli-sportelli-anagrafici'
TORINO = 'https://questure.poliziadistato.it/it/Torino/articolo/5730dcf12580c200733160'


def link(title, url): return {'label':title,'url':url}
def step(id, title, detail, action, actor='You', service=None):
    return dict(id=id,title=title,detail=detail,action=action,actor=actor,service=service)
def doc(id,title,detail,source=None): return dict(id=id,title=title,detail=detail,source=source)
def question(id,title,options): return dict(id=id,title=title,options=[{'value':v,'label':l} for v,l in options])


def build_plan(goal, city='', permit='', housing='', guest='', registration='', problem='', copies=''):
    city=city.strip(); local=city.casefold(); questions=[]; docs=[]; steps=[]; warnings=[]; kinds=[]
    if goal=='residence_permit_renewal':
        summary='Identify the correct renewal route, prepare the required evidence, then submit through the authorized channel.'
        if not permit: questions.append(question('permit','What kind of permit do you hold?', [('student','Study'),('work','Work'),('family','Family'),('other','Other / unsure')]))
        source=STUDENT if permit=='student' else CHANNEL
        steps.append(step('permit-channel','Confirm your renewal route','For study permits the official portal lists the postal route. For other categories, check your exact permit type before visiting a post office.' if permit!='student' else 'For the study permit listed as Code 24, use Sportello Amico. Check that this is your permit category.',link('Study permit requirements' if permit=='student' else 'Check eligible permit types',source),service='post' if permit=='student' else None))
        steps.append(step('permit-prepare','Prepare the application kit','For Code 24, complete and sign Modulo 1, collect the required copies and check the official fee and stamp instructions.' if permit=='student' else 'Use the official forms and check the category-specific attachment list before paying or submitting.',link('Official forms and instructions',FORMS)))
        docs=[doc('passport','Passport copy','For Code 24, copy the full passport or equivalent document.' if permit=='student' else 'Check the category-specific instructions for passport copies.',PORTAL),doc('permit','Current residence permit','Prepare a copy for renewal.',PORTAL)]
        if permit=='student':
            docs.extend([doc('form','Signed Modulo 1','Complete and sign the application for Code 24.',STUDENT),doc('study','Study progress evidence','Code 24 lists at least one passed exam for the first renewal, at least two for later renewals; force majeure exceptions exist.',STUDENT),doc('funds','Financial resources','Copy evidence of adequate funds covering the requested period; student workers may use Modulo 2.',STUDENT),doc('health','Health coverage','Copy insurance valid in Italy for illness and accidents across the requested period.',STUDENT),doc('fees','Stamp and payment receipts','Check the official costs and keep the required receipts.',PORTAL)])
            kinds.append('post')
        else: docs.append(doc('category','Permit-specific attachments','Select the exact permit category to see its supporting documentation.',CHANNEL))
        if not housing: questions.append(question('housing','How is your accommodation arranged?', [('rent','Rental contract'),('hosted','Hosted by someone'),('unresolved','Not arranged / unsure')]))
        if housing=='hosted':
            docs.append(doc('housing','Hospitality documentation','Candidate evidence only: confirm if accepted for this renewal.'))
            steps.append(step('housing-review','Check hospitality evidence','Do not assume that a hospitality declaration replaces every housing requirement.',link('Contact competent immigration office',POLICE),service='questura'))
        elif housing=='unresolved': warnings.append('Ask the competent authority or a patronato which housing evidence applies before relying on an alternative.')
        elif housing=='rent': docs.append(doc('housing','Rental evidence','Check whether your permit category requires housing evidence.'))
        steps.append(step('permit-submit','Submit through the confirmed channel','For the confirmed postal route, take the signed application in an open envelope and your original passport to Sportello Amico. Keep the receipt.' if permit=='student' else 'If the postal route applies, use an eligible Sportello Amico. Follow the receipt and official appointment instructions.',link('Official submission procedure',PORTAL),service='post' if permit=='student' else 'questura'))
        if permit=='student':
            steps.append(step('permit-appointment','Prepare for the Questura appointment','Follow the appointment notice. The general portal lists four white-background ID photos and payment proof for fingerprinting.',link('Appointment instructions',PORTAL),service='questura'))
            kinds.extend(['photo','stamp'])
        kinds.append('questura')
        warnings.append('Check renewal timing now using the official procedure and your permit expiry; no personal deadline has been calculated.')
    elif goal=='hospitality':
        summary='The host should check the reporting duty, prepare the declaration and identify the competent local public-security authority.'
        if not guest: questions.append(question('guest','Who is being hosted?', [('non_eu','Non-EU citizen / stateless person'),('eu','EU citizen'),('unsure','Not sure')]))
        if guest=='eu': warnings.append('The Article 7 non-EU hospitality route may not apply. Confirm whether another reporting rule applies before submitting anything.')
        elif guest=='non_eu': warnings.append('Time-sensitive: official police guidance describes written notification within 48 hours for hosting a non-EU citizen or stateless person. If late, contact the competent authority promptly; do not alter dates.')
        else: warnings.append('If the guest is non-EU or stateless, Article 7 reporting may be due within 48 hours. Confirm applicability promptly.')
        if guest!='eu':
            steps.append(step('host-form','Prepare the host’s declaration','Collect the host and guest identification details and accommodation address. Use the form required by the competent local office.',link('Article 7 guidance (national context)',HOST),'Host'))
            docs=[doc('host-id','Host identification','Have the host’s identification available; check copy requirements.',HOST),doc('guest-id','Guest identification','Have passport or identification details available.',HOST),doc('address','Accommodation address and local form','Confirm exact address and local attachments.',HOST)]
        authority=TORINO if local in ('torino','turin') else POLICE
        steps.append(step('host-authority','Identify the competent authority','In Turin, the police instructions distinguish city commissariati from provincial municipal police. Check the property’s jurisdiction.' if authority==TORINO else 'Check the office competent for the property address. The nearest Questura may not be the correct submission office.',link('Local police instructions' if authority==TORINO else 'Police office directory',authority),'Host', 'questura'))
        if guest!='eu': steps.append(step('host-submit','Send or deliver the declaration','Follow the competent office’s current submission method; retain evidence of submission.',link('Confirm local submission',authority),'Host'))
        kinds.append('questura')
    else:
        summary='Determine whether the online residence-change service applies, or contact the registry office of the destination municipality.'
        if not registration: questions.append(question('registration','Are you already registered as a resident in Italy?', [('yes','Yes'),('no','No / first registration'),('unsure','Not sure')]))
        if registration=='yes': steps.append(step('res-online','Try the online residence-change service','If eligible, use the ANPR reserved area with your digital identity.',link('Open ANPR',ANPR)))
        else: steps.append(step('res-eligibility','Check which registration channel applies','First registration and other cases may need municipal assistance. Do not assume the standard online change service applies.',link('Official online service scope',ANPR_INFO),service='registry'))
        steps.append(step('res-docs','Prepare address and identity evidence','Review the destination municipality’s requirements, including evidence of lawful occupancy where applicable.',link('Pavia residence instructions',PAVIA) if local=='pavia' else link('ANPR information',ANPR_INFO),service='registry'))
        docs=[doc('res-id','Identity evidence','Check the municipality’s document requirements.',PAVIA if local=='pavia' else None),doc('res-address','Housing / occupancy evidence','Check what is accepted for your circumstances.',PAVIA if local=='pavia' else None)]
        steps.append(step('res-submit','Submit and keep confirmation','Use the eligible online or municipal channel and keep the submission confirmation.',link('Open ANPR',ANPR) if registration=='yes' else (link('Pavia appointment notice',PAVIA_APPT) if local=='pavia' else link('Open ANPR',ANPR)),service=None if registration=='yes' else 'registry'))
        if registration!='yes' or problem: kinds.append('registry')
    if copies=='yes' and docs: kinds.append('print')
    if goal=='residence_permit_renewal' and permit=='student' and problem=='paperwork': kinds.append('university')
    if problem=='legal':
        kinds.append('lawyer'); warnings.append('A refusal, appeal or complex status issue can be time-sensitive. Seek qualified legal advice promptly; this tool does not determine appeal deadlines.')
    elif problem=='paperwork' or (goal=='residence_permit_renewal' and housing=='unresolved'): kinds.append('patronato')
    elif problem=='language': kinds.append('community')
    chosen=list(dict.fromkeys(kinds))
    if city:
        by_id={s['id']:s for s in services(city,goal)}
        places=[{**by_id[k], 'nearby_url':maps_url(DIRECTORIES[k][1]+' near me')} for k in chosen]
    else: places=[]
    return dict(goal=goal,title=GOALS[goal],summary=summary,steps=steps,documents=docs,questions=questions,warnings=warnings,services=places,service_categories=chosen,city=city,source_status='Curated starter guidance from official search-indexed pages; local rules and current availability require confirmation.')
