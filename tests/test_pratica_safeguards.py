import sqlite3
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel
from backend.core import demo_middleware
from backend.core.session_context import current_owner
from backend.storage import database


class Case(BaseModel):
    id: str
    updated_at: datetime
    text: str = 'synthetic'


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(database,'DB_PATH',tmp_path/'legacy.db')
    monkeypatch.setattr(database,'AdministrativeCase',Case)
    legacy=Case(id='legacy',updated_at=datetime.now(timezone.utc))
    with sqlite3.connect(database.DB_PATH) as c:
        c.execute('CREATE TABLE cases(id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
        c.execute('INSERT INTO cases VALUES (?,?)',(legacy.id,legacy.model_dump_json()))
    database.init_database(); database.init_database()
    monkeypatch.setattr(demo_middleware,'settings',SimpleNamespace(demo_mode=True,demo_session_secret='x'*64,demo_secure_cookie=False,demo_password='',demo_ai_budget=4,demo_session_ai_budget=2))
    app=FastAPI()
    demo_middleware.install_demo_protection(app)
    @app.get('/api/cases')
    def cases(): return database.list_cases()
    @app.post('/api/cases/{cid}')
    def create(cid:str):
        try: return database.save_case(Case(id=cid,updated_at=datetime.now(timezone.utc)))
        except PermissionError: raise HTTPException(403)
    @app.get('/api/cases/{cid}')
    def get(cid:str):
        case=database.get_case(cid)
        if case is None: raise HTTPException(404)
        return case
    @app.patch('/api/cases/{cid}')
    def update(cid:str):
        case=database.update_case(cid,lambda case:case.model_copy(update={'text':'updated'}))
        if case is None: raise HTTPException(404)
        return case
    @app.post('/api/cases/{cid}/analyze')
    def analyze(cid:str): return {'ok':True}
    return app


def test_legacy_migration_and_session_isolation(app):
    assert current_owner.get()=='local'
    assert database.get_case('legacy') is not None
    with TestClient(app) as a, TestClient(app) as b:
        assert a.get('/api/cases').json()==[]
        assert a.post('/api/cases/a').status_code==200
        assert a.get('/api/cases/a').status_code==200
        assert b.get('/api/cases').json()==[]
        assert b.get('/api/cases/a').status_code==404
        assert b.patch('/api/cases/a').status_code==404
        assert b.post('/api/cases/a').status_code==403
        assert a.patch('/api/cases/a').json()['text']=='updated'
        assert a.get('/api/cases/legacy').status_code==404
        assert b.post('/api/cases/b').status_code==200
        assert len(a.get('/api/cases').json())==1
    assert database.get_case('legacy') is not None


def test_budget_and_origin(app):
    with TestClient(app) as a, TestClient(app) as b, TestClient(app) as c:
        assert a.post('/api/cases/a',headers={'Origin':'https://example.org'}).status_code==403
        assert a.post('/api/cases/a/analyze').status_code==200
        assert a.post('/api/cases/a/analyze').status_code==429
        assert b.post('/api/cases/b/analyze').status_code==200
        assert c.post('/api/cases/c/analyze').status_code==429


def test_cookie_tampering(app):
    with TestClient(app) as a, TestClient(app) as b:
        assert a.post('/api/cases/a').status_code==200
        cookie=a.cookies.get('pratica_session')
        assert cookie
        b.cookies.set('pratica_session',cookie+'tamper')
        assert b.get('/api/cases/a').status_code==404
