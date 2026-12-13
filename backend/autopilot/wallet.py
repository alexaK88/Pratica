"""Session-scoped synthetic wallet. Original PDF bytes are never stored."""
import json
from datetime import datetime, timezone
from contextlib import contextmanager, closing
import sqlite3
from backend.storage import database
from backend.core.session_context import current_owner
from backend.core.navigator_models import NavigatorAnswers
from fastapi import HTTPException

LABELS={'city':'Municipality','permit':'Permit category','housing':'Accommodation arrangement','registration':'Already registered as resident','given_name':'Applicant given name','family_name':'Applicant family name','problem':'Type of assistance needed','copies':'Copies requested','guest':'Guest category'}
WALLET_KEYS={'city','permit','housing','registration','given_name','family_name'}
CASE_KEYS={'residence_permit_renewal':{'city','permit','housing','problem','copies'},'hospitality':{'city','guest','problem','copies'},'residence_change':{'city','registration','problem','copies'}}

@contextmanager
def transaction():
    with closing(sqlite3.connect(database.DB_PATH)) as db,db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS autopilot_wallet(owner_id TEXT PRIMARY KEY, version INTEGER NOT NULL, payload TEXT NOT NULL)')
        yield db

def load(db):
    row=db.execute('SELECT version,payload FROM autopilot_wallet WHERE owner_id=?',(current_owner.get(),)).fetchone()
    return {'version':row[0],'facts':json.loads(row[1])} if row else {'version':0,'facts':{}}

def write(db,wallet):
    wallet['version']+=1
    db.execute('INSERT INTO autopilot_wallet(owner_id,version,payload) VALUES(?,?,?) ON CONFLICT(owner_id) DO UPDATE SET version=excluded.version,payload=excluded.payload',(current_owner.get(),wallet['version'],json.dumps(wallet['facts'],ensure_ascii=False)))
    return wallet

def get_wallet():
    with transaction() as db: return load(db)

def owned_case(db,cid):
    from backend.core.models import AdministrativeCase
    row=db.execute('SELECT payload FROM cases WHERE id=? AND owner_id=?',(cid,current_owner.get())).fetchone()
    if not row: raise HTTPException(404,'Workspace not found.')
    case=AdministrativeCase.model_validate_json(row[0])
    if not case.navigator_profile: raise HTTPException(404,'Workspace not found.')
    return case

def save(db,case):
    case.updated_at=datetime.now(timezone.utc)
    db.execute('UPDATE cases SET payload=? WHERE id=? AND owner_id=?',(case.model_dump_json(),case.id,current_owner.get()))

def normalize(key,value):
    value=' '.join(value.split())
    if not value or len(value)>80 or any(ord(c)<32 for c in value): raise ValueError('Invalid fact')
    if key in {'given_name','family_name'}:
        if not all(c.isalpha() or c in " -’'." for c in value): raise ValueError('Invalid name')
        return value
    if key not in {'city','permit','housing','registration','problem','copies','guest'}: raise ValueError('Invalid fact')
    return getattr(NavigatorAnswers.model_validate({key:value}),key)

def confirmed(candidate,report_id):
    return {'key':candidate['key'],'value':candidate['value'],'source':{'case_id':candidate['case_id'],'report_id':report_id,'page':candidate['page'],'document':candidate['document']},'confirmed_at':datetime.now(timezone.utc).isoformat()}
