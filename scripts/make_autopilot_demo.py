"""Generate deliberately fictional, watermarked PDF inputs for the demo only."""
from pathlib import Path
import pymupdf

OUT=Path(__file__).resolve().parents[1]/'demo'
OUT.mkdir(exist_ok=True)

def sample(name,title,lines,fields=()):
    with pymupdf.open() as doc:
        page=doc.new_page(width=595,height=842)
        page.insert_text((48,57),'PRATICA / SYNTHETIC TEST FIXTURE',fontsize=12,color=(0.12,0.36,0.29))
        page.insert_text((48,83),'NOT AN OFFICIAL DOCUMENT',fontsize=18,color=(0.6,0.15,0.12))
        page.insert_text((48,125),title,fontsize=17)
        y=164
        for line in lines:
            page.insert_text((48,y),line,fontsize=11);y+=24
        for label in fields:
            page.insert_text((48,y),label,fontsize=11)
            w=pymupdf.Widget();w.field_name=label;w.field_label=label;w.field_type=pymupdf.PDF_WIDGET_TYPE_TEXT;w.field_value='';w.border_color=(0.45,0.6,0.54);w.border_width=0.8;w.fill_color=(0.97,0.99,0.97);w.rect=pymupdf.Rect(48,y+8,430,y+34);page.add_widget(w);y+=60
        page.insert_text((48,790),'Fictional data for software testing only. Do not submit to any authority.',fontsize=10,color=(0.4,0.4,0.4))
        doc.save(OUT/name)

if __name__=='__main__':
    sample('01-synthetic-student-record.pdf','Fictional student record',[
        'Applicant given name: Ada', 'Applicant family name: Example',
        'Current municipality: Pavia', 'Current residence permit category: student',
        'Study progress: two examinations passed in this fictional record.',
        'This record does not attest to any real enrollment or examination.'])
    sample('02-synthetic-document-request.pdf','Fictional request for additional documents',[
        'Applicant: Ada Example', 'Current municipality: Pavia',
        'Procedure: renewal of a student residence permit (fictional scenario).',
        'Please provide evidence of study progress and health coverage.',
        'Please bring photocopies of the supporting documents.',
        'Illustrative response date as written: 15 December 2026.',
        'No real deadline, request or authority is represented.'])
    sample('03-synthetic-blank-form.pdf','Fictional editable application draft',[
        'This is a test form, not a government application.',
        'Use it to check suggested fields and the draft package export.'],
        ['Applicant given name','Applicant family name','Municipality','Applicant reference (leave empty)'])
    print(f'Demo files created in {OUT}')
