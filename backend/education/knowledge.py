"""Small, source-linked learning catalog. Not a legal rules engine.

Content is intentionally separate from plan steps and evidence fingerprints.
Explanations do not change case state or invent administrative prerequisites.
Public references were reviewed from official search-indexed descriptions on
2026-12-13; no live legal verification or current office checks are implied.
"""
from backend.navigator.plans import PORTAL, STUDENT, CHANNEL, FORMS, HOST, POLICE, ANPR_INFO, ANPR

LABOUR = 'https://lavoro.gov.it/temi-e-priorita/previdenza/focus-on/vigilanza-istituti-patronato/pagine/default'
LAWYERS = 'https://servizi.cassaforense.it/CFor/ElencoNazionaleAvvocati/elenconazionaleavvocati_pg.cfm'
DIRECTORY = 'https://www.portaleimmigrazione.it/ITA/ricercastrutture.html'
VERSION = 'learning-v1'


def term(name, meaning, url=None, label='Official reference'):
    return {'term':name, 'meaning':meaning, 'source':{'label':label,'url':url} if url else None}

TERMS = {
    'permesso': term('Permesso di soggiorno', 'Residence permit. Its category matters because administrative procedures and supporting evidence can differ.', PORTAL, 'Portale Immigrazione'),
    'sportello': term('Sportello Amico', 'A designated postal counter. Eligible immigration applications can be submitted through this network; the postal counter is not the authority that decides the application.', PORTAL, 'Portale Immigrazione — procedure'),
    'kit': term('Kit postale', 'The postal application package used for eligible residence permit procedures. Check the applicable forms and supporting documents before submission.', FORMS, 'Portale Immigrazione — forms'),
    'modulo': term('Modulo 1', 'An application form in the residence permit paperwork. Check the official instructions for the category you are applying under.', STUDENT, 'Portale Immigrazione — study permit'),
    'ricevuta': term('Ricevuta', 'Receipt or acknowledgment of a submission or payment. A postal application receipt can include codes for checking progress; it is not itself a decision approving an application.', PORTAL, 'Portale Immigrazione — procedure'),
    'questura': term('Questura', 'Provincial police headquarters. Its immigration office handles relevant residence permit procedures and appointments; confirm the responsible office before going.', PORTAL, 'Portale Immigrazione — procedure'),
    'fingerprints': term('Rilievi fotodattiloscopici', 'Identification procedures involving photographs and fingerprints. Follow your actual immigration appointment notice.', PORTAL, 'Portale Immigrazione — procedure'),
    'marca': term('Marca da bollo', 'A revenue stamp used for certain administrative formalities. Check whether one applies and its amount before buying it.', PORTAL, 'Portale Immigrazione — procedure'),
    'ospitalita': term('Dichiarazione di ospitalità', 'A declaration about providing accommodation. Under the Article 7 non-EU hospitality route, the reporting responsibility is the host’s; it is not the same as a residence registration.', HOST, 'Polizia di Stato — Article 7 context'),
    'ospitante': term('Ospitante / ospite', 'Ospitante means host; ospite means guest. Do not mix their roles or signatures when preparing a declaration.', HOST, 'Polizia di Stato — Article 7 context'),
    'competenza': term('Autorità competente', 'The public authority responsible for a specific procedure or location. The closest office may not have responsibility for your case.', POLICE, 'Polizia di Stato — offices'),
    'comune': term('Comune', 'Municipal administration. Its relevant office handles local population-register services.', ANPR_INFO, 'Ministero dell’Interno — residence change'),
    'anagrafe': term('Anagrafe', 'Population register and municipal registry service. Residence registration concerns registered residence; it is a separate procedure from residence permit renewal.', ANPR_INFO, 'Ministero dell’Interno — residence change'),
    'anpr': term('ANPR', 'Anagrafe Nazionale della Popolazione Residente: the national population register. Eligible users can request a change of residence online.', ANPR_INFO, 'Ministero dell’Interno — online service'),
    'identity': term('SPID / CIE / CNS', 'Digital identity methods listed for access to the ANPR reserved area. Use the official login, not a third-party form asking for credentials.', ANPR_INFO, 'Ministero dell’Interno — online service'),
    'patronato': term('Patronato', 'An organization providing assistance and information, including some immigration procedures. Check the local office’s scope and any charges.', LABOUR, 'Ministero del Lavoro — patronati'),
    'avvocato': term('Avvocato', 'A qualified lawyer. Check professional registration and the relevant specialization before arranging legal assistance.', LAWYERS, 'National lawyer directory'),
    'copisteria': term('Copisteria', 'A print and photocopy shop, not an administrative authority. It can help prepare copies but cannot decide whether a document will be accepted.'),
    'fototessera': term('Fototessera', 'An identification photograph. Check the size, background and number requested before ordering photos.', PORTAL, 'Portale Immigrazione — procedure'),
    'translation': term('Traduzione / interprete', 'Translation converts written content; interpretation helps with spoken communication. Check whether your procedure specifically needs a certified translation.'),
    'student-office': term('Ufficio studenti internazionali', 'University international student services. Ask your own institution about the evidence it can issue or assistance it provides.'),
    'community': term('Sportello immigrati', 'A local migrant support desk. Services vary by organization, so confirm language and administrative support before visiting.'),
}

# Why a preparation action matters; a mistake to avoid; relevant terms.
# These are explanatory summaries, not additional requirements.
STEPS = {
    'permit-channel': ('The permit category determines which application channel and instructions are relevant.', 'An eligible postal branch is not interchangeable with every post office or immigration desk.', ('permesso','sportello','questura')),
    'permit-prepare': ('A category-specific application package helps the receiving office review the relevant information.', 'Do not copy a checklist for another permit category or buy fees and stamps before checking the instructions.', ('kit','modulo','marca')),
    'housing-review': ('Accommodation arrangements and the evidence accepted for a permit procedure are separate questions.', 'A hospitality declaration, a rental contract and residence registration do not establish the same thing.', ('ospitalita','anagrafe')),
    'permit-submit': ('Submission starts the relevant administrative process; preparation alone does not submit an application.', 'Keep the receipt and follow the actual appointment instructions. Submission is not approval.', ('sportello','ricevuta','questura')),
    'permit-appointment': ('The immigration appointment is a separate stage from initial application submission.', 'Use your actual notice for the location, date and document requirements instead of assuming any police office will work.', ('questura','fingerprints','fototessera')),
    'host-form': ('The declaration records who provides accommodation, who is hosted and where.', 'Do not interchange host and guest details, invent dates or treat this declaration as residence registration.', ('ospitalita','ospitante')),
    'host-authority': ('The property location determines which local public-security office should receive the declaration.', 'Do not rely only on the nearest Questura. Verify the office responsible for the property.', ('competenza','questura')),
    'host-submit': ('Preparing the declaration and actually notifying the authority are distinct actions.', 'Retain evidence of notification; confirm the current local channel and follow time-sensitive guidance promptly.', ('ospitalita','ricevuta','competenza')),
    'res-online': ('Eligible residence changes can be sent digitally to the responsible municipality.', 'A digital identity lets you access the portal; it does not by itself establish eligibility for this procedure.', ('anpr','identity','comune')),
    'res-eligibility': ('First registration and changes to an existing registration can involve different routes.', 'Do not assume the standard online residence-change service covers every registration situation.', ('anagrafe','anpr','comune')),
    'res-docs': ('The registry needs to evaluate the person and address relevant to the registration.', 'Check the destination municipality’s evidence instructions rather than assuming a housing document is always sufficient.', ('anagrafe','comune')),
    'res-submit': ('The eligible channel sends the residence declaration to the responsible municipality.', 'A submission confirmation is not a guarantee of acceptance or completion.', ('anpr','comune','ricevuta')),
}
EVIDENCE = {
    'passport': ('Identity evidence helps connect an application to the correct person.', 'Confirm which pages or copies your category requires; do not send extra identity details to unknown services.', ('permesso',)),
    'permit': ('The current permit identifies the category and existing administrative document being renewed.', 'A permit copy and a submission receipt are distinct documents.', ('permesso','ricevuta')),
    'form': ('The signed form records the application and the applicant’s declarations.', 'Review all fields and signatures before relying on a prepared draft.', ('modulo','kit')),
    'study': ('Study-related evidence helps the authority assess the study-specific renewal requirements.', 'Do not assume an enrolment certificate alone proves study progress; check the current category instructions.', ('permesso','student-office')),
    'funds': ('Financial evidence relates to the resources relevant to the requested stay.', 'Check the applicable period and accepted evidence; do not assume one document is sufficient.', ('permesso',)),
    'health': ('Health coverage evidence relates to insurance for the requested period under the study route.', 'Review the coverage and applicable period rather than checking only the insurer’s name.', ('permesso',)),
    'fees': ('Payment evidence documents administrative charges where applicable.', 'Check current official costs; paying a fee is not an approval decision.', ('marca','ricevuta')),
    'category': ('Supporting evidence differs between permit categories.', 'Confirm the exact category before using another applicant’s document list.', ('permesso',)),
    'housing': ('Housing documents can record different aspects of accommodation or occupancy.', 'This is candidate evidence only. Confirm applicability and acceptance for this procedure.', ('ospitalita','anagrafe')),
    'host-id': ('Host identification helps identify the person making the declaration.', 'Keep host and guest identification separate.', ('ospitante','ospitalita')),
    'guest-id': ('Guest identification helps identify the person receiving accommodation.', 'The guest is not automatically the person responsible for reporting hospitality.', ('ospitante','ospitalita')),
    'address': ('The property address helps determine the responsible local office.', 'Use the actual accommodation address and check local form requirements.', ('competenza','ospitalita')),
    'res-id': ('Identity information helps the registry associate the request with the right person.', 'Check the municipality’s document instructions.', ('anagrafe',)),
    'res-address': ('Address and occupancy evidence help explain the residence being declared.', 'Confirm what evidence applies to your housing arrangement.', ('anagrafe','comune')),
}
QUESTIONS = {
    'permit': ('Your answer determines which permit-specific instructions the starter route displays.', 'Choose unsure if you cannot identify the category; unrelated preparation can continue.', ('permesso',)),
    'housing': ('Your answer changes which accommodation evidence and assistance options are suggested.', 'Being hosted is not the same as having registered residence.', ('ospitalita','anagrafe')),
    'guest': ('The Article 7 hospitality route concerns non-EU citizens and stateless persons.', 'If unsure, confirm applicability promptly instead of guessing.', ('ospitalita','ospitante')),
    'registration': ('The online residence-change route depends on whether this is an eligible registration change.', 'First registration may need a different channel.', ('anpr','anagrafe')),
}
SERVICES = {
    'post': ('The postal network can receive certain eligible immigration applications.', 'Check the branch participates in the service and your application category is eligible.', ('sportello','ricevuta')),
    'questura': ('This category helps you identify the responsible police or immigration office.', 'Nearest does not mean competent. Confirm jurisdiction and appointment instructions.', ('questura','competenza')),
    'registry': ('The registry handles relevant local population-register procedures.', 'Use the responsible municipality and check if an online route is available first.', ('comune','anagrafe','anpr')),
    'print': ('A copyshop can prepare physical copies when your procedure needs them.', 'Check the required pages and format before printing.', ('copisteria',)),
    'photo': ('A photo service can prepare identification photographs where requested.', 'Confirm the official photo specifications first.', ('fototessera',)),
    'stamp': ('A retailer may sell revenue stamps used in administrative procedures.', 'Check whether a stamp is actually required and its amount.', ('marca',)),
    'patronato': ('Administrative support can help you understand and prepare paperwork.', 'Confirm scope, language availability and charges; assistance is not an official decision.', ('patronato',)),
    'lawyer': ('Qualified legal assistance is appropriate when a refusal, dispute or complex legal issue needs review.', 'Check professional registration and specialization. Do not assume a directory result is a verified match.', ('avvocato',)),
    'community': ('Local support organizations may help with language or administrative navigation.', 'Confirm the actual services before relying on a listed organization.', ('community',)),
    'university': ('Your university may issue relevant study evidence or offer student support.', 'Contact your own institution and check which document the authority needs.', ('student-office',)),
    'translation': ('Language support can make paperwork and appointments easier to understand.', 'Check whether formal certification is required for a translation.', ('translation',)),
}


def _note(entry, *, sources=(), factors=(), unlocks=(), waiting=()):
    why, caution, terms = entry
    refs = []
    for source in sources:
        if source and source['url'] not in {s['url'] for s in refs}:
            refs.append(source)
    return {'why':why, 'avoid':caution, 'terms':list(terms), 'sources':refs,
            'factors':list(factors), 'unlocks':list(unlocks), 'waiting':list(waiting)}


def _factors(node, answers):
    # Only relevant categorical choices; never copy municipality, raw document
    # text, identity values, dates or case identifiers into learning metadata.
    ref = node['reference_id']
    out = []
    if ref.startswith('permit-') or ref in {'form','study','funds','health','fees','category','permit','passport'}:
        if answers.permit:
            out.append('Permit category: '+{'student':'Study','work':'Work','family':'Family','other':'Other / unsure'}[answers.permit])
    if ref in {'housing','housing-review'} and answers.housing:
        out.append('Accommodation: '+{'rent':'Rental contract','hosted':'Hosted by someone','unresolved':'Unresolved'}[answers.housing])
    if (ref.startswith('host-') or ref in {'guest-id','address'}) and answers.guest:
        out.append('Guest category: '+{'non_eu':'Non-EU / stateless','eu':'EU','unsure':'Uncertain'}[answers.guest])
    if ref.startswith('res-') and answers.registration:
        out.append('Registration: '+{'yes':'Already registered','no':'First registration','unsure':'Uncertain'}[answers.registration])
    return out


def _service_factors(service_id, answers):
    if service_id=='post' and answers.permit=='student':
        return ['Study permit route selected']
    if service_id=='print' and answers.copies=='yes':
        return ['You indicated that you need printing or photocopies']
    if service_id=='patronato':
        return [label for applies,label in [(answers.problem=='paperwork','Paperwork assistance requested or identified'),(answers.housing=='unresolved','Accommodation evidence unresolved')] if applies]
    if service_id=='lawyer' and answers.problem=='legal':
        return ['Legal issue or refusal identified in your case']
    if service_id=='community' and answers.problem=='language':
        return ['Language assistance requested']
    if service_id=='university' and answers.permit=='student':
        return ['Study permit and paperwork assistance']
    if service_id=='registry' and answers.registration in {'no','unsure'}:
        return ['First registration or registration status uncertain']
    return []


def build_learning(plan, graph, profile):
    """Deterministic explanations derived from the exact active preparation graph."""
    nodes = {n['id']:n for n in graph['nodes']}
    notes = {}
    active_terms = set()
    for n in nodes.values():
        ref = n['reference_id']
        if n['kind']=='step' and ref.startswith('doc-'):
            # Never include document-derived wording in the AI education payload.
            entry = ('A request you reviewed in your document was added to this route.', 'The AI extraction is not an official legal interpretation. Check the original request, date and response channel.', ())
        else:
            entry = {'step':STEPS, 'evidence':EVIDENCE, 'question':QUESTIONS}[n['kind']].get(ref)
        if not entry:
            continue
        unlocked = [other['id'] for other in nodes.values() if n['id'] in other['blockers']]
        notes[n['id']] = _note(entry, sources=[n['action']], factors=_factors(n,profile.answers), unlocks=unlocked, waiting=n['blockers'])
        active_terms.update(entry[2])
    service_notes = {}
    for s in plan['services']:
        entry = SERVICES.get(s['id'])
        if entry:
            service_notes[s['id']] = _note(entry, sources=[{'label':'Official directory', 'url':s['official_url']}] if s.get('official_url') else [], factors=_service_factors(s['id'],profile.answers))
            active_terms.update(entry[2])
    # Questions and service suggestions are selected by the real plan, not a global glossary dump.
    return {'version':VERSION, 'source_status':'Curated educational summaries based on official search-indexed references. Not a current legal determination.',
            'nodes':notes,'services':service_notes,'glossary':{k:v for k,v in TERMS.items() if k in active_terms}}
