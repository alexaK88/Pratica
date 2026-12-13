"""Fill existing text widgets in a blank/synthetic AcroForm. No OCR, signatures or provider calls."""
import hashlib
import json
from typing import Annotated
import pymupdf
from fastapi import APIRouter, HTTPException, Request, UploadFile, File, Form
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from backend.core.config import settings
from backend.core.session_context import current_owner

MAX_BYTES = 5 * 1024 * 1024
MAX_FIELDS = 100

class FieldValues(BaseModel):
    model_config=ConfigDict(extra='forbid')
    digest: str = Field(pattern=r'^[a-f0-9]{64}$')
    values: dict[str, Annotated[str, Field(max_length=500)]] = Field(max_length=MAX_FIELDS)


def open_blank(pdf):
    if len(pdf)>MAX_BYTES or not pdf.startswith(b'%PDF-'):
        raise HTTPException(400,'Use a PDF of at most 5 MiB.')
    try:
        doc=pymupdf.open(stream=pdf,filetype='pdf')
        if doc.needs_pass or not 1<=doc.page_count<=10:
            doc.close();raise HTTPException(400,'Use an unencrypted PDF with 1–10 pages.')
        # Do not edit documents with existing signatures, encryption or XFA.
        if doc.get_sigflags()>0:
            doc.close();raise HTTPException(400,'Signed PDFs are not supported.')
        if doc.xref_get_key(doc.pdf_catalog(),'AcroForm/XFA')[0]!='null':
            doc.close();raise HTTPException(400,'XFA forms are not supported.')
        return doc
    except (RuntimeError, ValueError, TypeError) as exc:
        raise HTTPException(400,'Unable to open PDF.') from exc


def scan(doc):
    result=[]
    for i,page in enumerate(doc):
        for w in page.widgets() or []:
            if w.field_type!=pymupdf.PDF_WIDGET_TYPE_TEXT or w.field_flags & (1|8192):continue
            # Never include existing values in the response. Only empty text widgets are editable.
            if w.field_value not in ('',None):continue
            result.append({'id':f'{i}:{w.xref}','label':str(w.field_label or w.field_name or 'Text field')[:150],'page':i+1,'max_length':min(w.text_maxlen or 500,500)})
            if len(result)>MAX_FIELDS:raise HTTPException(400,'Too many editable fields.')
    return result


def fill_pdf(pdf:bytes,payload:str)->bytes:
    try: body=FieldValues.model_validate_json(payload)
    except ValidationError as exc:raise HTTPException(422,'Invalid form values.') from exc
    if hashlib.sha256(pdf).hexdigest()!=body.digest:raise HTTPException(409,'The PDF changed after inspection.')
    with open_blank(pdf) as doc:
        allowed={f['id']:f for f in scan(doc)}
        for k,v in body.values.items():
            if k not in allowed or len(v)>allowed[k]['max_length'] or any(ord(c)<32 and c not in '\n\t' for c in v):raise HTTPException(422,'Unknown field or invalid value.')
        try:
            for i,page in enumerate(doc):
                for widget in page.widgets() or []:
                    k=f'{i}:{widget.xref}'
                    if k in body.values:
                        widget.field_value=body.values[k];widget.update()
            # Remove interactive actions where supported. The input is still untrusted.
            doc.scrub(attached_files=True,embedded_files=True,javascript=True,reset_fields=False,reset_responses=False,remove_links=False,metadata=False,xml_metadata=False,thumbnails=False,hidden_text=False,clean_pages=False,redactions=False)
            data=doc.tobytes(garbage=4,deflate=True)
        except (RuntimeError,ValueError,TypeError) as exc:raise HTTPException(422,'Unable to fill this PDF. Use an ordinary fillable PDF.') from exc
    return data

def install_forms(app):
    router=APIRouter(prefix='/api/navigator/forms',tags=['Blank PDF forms'])
    def authorized(request,consent):
        uid=request.scope.get('session',{}).get('owner_id')
        if not settings.demo_mode or not uid or uid=='local' or current_owner.get()!=uid or request.headers.get('X-Pratica-Connect')!='1':raise HTTPException(403,'Isolated demo session required.')
        if not consent:raise HTTPException(400,'Explicit consent required. Use only blank or synthetic forms.')
    def read(file):
        try:return file.file.read(MAX_BYTES+1)
        finally:file.file.close()
    @router.post('/inspect')
    def inspect(request:Request,file:UploadFile=File(...),consent:bool=Form(...)):
        authorized(request,consent); pdf=read(file)
        with open_blank(pdf) as doc:
            return {'digest':hashlib.sha256(pdf).hexdigest(),'fields':scan(doc),'pages':doc.page_count}
    @router.post('/fill')
    def fill(request:Request,file:UploadFile=File(...),consent:bool=Form(...),payload:str=Form(...,max_length=100000)):
        authorized(request,consent); pdf=read(file)
        data=fill_pdf(pdf,payload)
        return Response(data,media_type='application/pdf',headers={'Content-Disposition':'attachment; filename="pratica-draft.pdf"','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})
    app.include_router(router)
