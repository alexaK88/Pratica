"""Deterministic draft assembly, no official submission and no unreviewed dates."""
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
import json
from backend.navigator.workspace import route,proposals
from backend.navigator.compiler import compile_route
from backend.navigator.reminders import calendar_file,written_date


def enquiry(case,plan):
    terms={'hospitality':'dichiarazione di ospitalità','residence_change':'iscrizione anagrafica o cambio di residenza','residence_permit_renewal':'rinnovo del permesso di soggiorno'}
    term=terms[plan['goal']]; city=plan['city']
    return f'Oggetto: Richiesta informazioni — {term}\n\nGentili Signore e Signori,\n\nvorrei chiedere conferma della documentazione necessaria e delle modalità di presentazione della pratica relativa a {term}'+(f' nel Comune di {city}' if city else '')+'. Potreste indicarmi l’ufficio competente e se è necessario un appuntamento?\n\nCordiali saluti,\n[Nome e cognome]\n'


def assemble(case, wallet, filled_pdf=None):
    p=case.navigator_profile;plan=route(p,case);graph=compile_route(plan,p)
    rows={n['id']:n for n in graph['nodes']}
    lines=[plan['title'],f"Municipality: {plan['city'] or 'Not confirmed'}",'DRAFT — user-reviewed preparation only, not a submission-ready or legal determination.','', 'DO NEXT']
    for id in graph['ready_ids']:
        n=rows[id];lines.extend([f"- {n['title']}",n['detail'],n['action']['url'] if n['action'] else ''])
    lines+=['','BLOCKED PREPARATION']
    for id in graph['blocked_ids']:
        n=rows[id];lines.append(f"- {n['title']}: waiting on "+', '.join(rows[x]['title'] for x in n['blockers']))
    lines+=['','EVIDENCE INVENTORY']
    for d in plan['documents']:
        lines.append(f"- {d['title']}: "+('user-reported available' if d['id'] in p.available_documents else 'outstanding / unknown'))
        if d.get('source'):lines.append(d['source'])
    lines+=['','SERVICES (verify suitability and jurisdiction before visiting)']
    for s in plan['services']:
        lines.extend([s['title'],s['note'],s['search_url'],s['official_url'] or ''])
    lines+=['','UNRESOLVED / LIMITATIONS',*plan['warnings'],'Original documents are not included. Attach reviewed originals yourself. Verify every draft before use.']
    output=BytesIO()
    with ZipFile(output,'w',ZIP_DEFLATED) as z:
        z.writestr('01-preparation.txt','\n'.join(lines))
        z.writestr('02-enquiry-it.txt',enquiry(case,plan))
        z.writestr('03-evidence-inventory.json',json.dumps({'evidence':[{'title':d['title'],'available':d['id'] in p.available_documents,'source':d.get('source'),'reviewed_binding':p.evidence_bindings.get(d['id'])} for d in plan['documents']],'reviewed_document_reports':[{'id':r.id,'title':r.analysis.title,'pages':r.page_count} for r in case.documents]},ensure_ascii=False,indent=2))
        if filled_pdf: z.writestr('04-reviewed-form-draft.pdf',filled_pdf)
        for i,proposal in enumerate(proposals(case)):
            day=written_date(proposal['date_as_written'])
            if proposal['id'] in p.approved_document_actions and day and day.year<9999:
                z.writestr(f'reminders/{i+1:02}.ics',calendar_file(case.id,proposal,day))
    return output.getvalue()
