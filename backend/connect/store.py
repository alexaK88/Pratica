from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path


class StoreError(Exception):
    def __init__(self, status: int, message: str):
        self.status, self.message = status, message
        super().__init__(message)


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class ConnectStore:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def transaction(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            db.execute('''CREATE TABLE IF NOT EXISTS consultations (
                id TEXT PRIMARY KEY, owner TEXT NOT NULL, reviewer TEXT,
                provider TEXT NOT NULL, case_id TEXT NOT NULL,
                snapshot TEXT NOT NULL, question TEXT NOT NULL,
                status TEXT NOT NULL, review TEXT NOT NULL DEFAULT '',
                invite_hash TEXT UNIQUE, invite_until INTEGER NOT NULL,
                created INTEGER NOT NULL, updated INTEGER NOT NULL
            )''')
            db.execute('BEGIN IMMEDIATE')
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    @staticmethod
    def public(row):
        return {
            'id': row['id'], 'provider_id': row['provider'],
            'case_id': row['case_id'], 'snapshot': json.loads(row['snapshot']),
            'question': row['question'], 'status': row['status'],
            'review': row['review'], 'claimed': row['reviewer'] is not None,
            'created_at': row['created'], 'updated_at': row['updated'],
        }

    def create(self, owner, provider, case_id, snapshot, question):
        token, cid, now = secrets.token_urlsafe(32), uuid.uuid4().hex, int(time.time())
        with self.transaction() as db:
            if db.execute('SELECT count(*) FROM consultations WHERE owner=?', (owner,)).fetchone()[0] >= 10:
                raise StoreError(429, 'Demo consultation limit reached.')
            if db.execute('SELECT count(*) FROM consultations').fetchone()[0] >= 200:
                raise StoreError(429, 'Demo storage limit reached.')
            db.execute('''INSERT INTO consultations
                (id, owner, provider, case_id, snapshot, question, status,
                 invite_hash, invite_until, created, updated)
                VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?, ?, ?)''',
                (cid, owner, provider, case_id, json.dumps(snapshot), question,
                 digest(token), now + 86400, now, now))
            return self.public(db.execute('SELECT * FROM consultations WHERE id=?', (cid,)).fetchone()), token

    def list(self, owner, role):
        column = 'owner' if role == 'personal' else 'reviewer'
        with self.transaction() as db:
            rows = db.execute(f'SELECT * FROM consultations WHERE {column}=? ORDER BY updated DESC', (owner,)).fetchall()
            return [self.public(r) for r in rows]

    def claim(self, reviewer, token):
        with self.transaction() as db:
            row = db.execute('SELECT * FROM consultations WHERE invite_hash=?', (digest(token),)).fetchone()
            if not row or row['invite_until'] < time.time() or row['status'] != 'pending' or row['reviewer']:
                raise StoreError(404, 'Invitation unavailable or expired.')
            if row['owner'] == reviewer:
                raise StoreError(409, 'Use a separate browser session for the demo professional.')
            db.execute('UPDATE consultations SET reviewer=?, invite_hash=NULL, updated=? WHERE id=?', (reviewer, int(time.time()), row['id']))
            return self.public(db.execute('SELECT * FROM consultations WHERE id=?', (row['id'],)).fetchone())

    def act(self, actor, cid, action, review=''):
        with self.transaction() as db:
            row = db.execute('SELECT * FROM consultations WHERE id=?', (cid,)).fetchone()
            if not row or actor not in (row['owner'], row['reviewer']):
                raise StoreError(404, 'Consultation not found.')
            now = int(time.time())
            if action == 'revoke':
                if actor != row['owner']:
                    raise StoreError(403, 'Only the case owner can revoke sharing.')
                if row['status'] == 'revoked':
                    raise StoreError(409, 'Sharing already revoked.')
                db.execute("UPDATE consultations SET status='revoked', reviewer=NULL, invite_hash=NULL, snapshot='{}', question='', review='', updated=? WHERE id=?", (now, cid))
            else:
                if actor != row['reviewer']:
                    raise StoreError(403, 'Only the invited reviewer can perform this action.')
                transitions = {('pending','accept'):'accepted', ('pending','decline'):'declined', ('accepted','review'):'reviewed'}
                status = transitions.get((row['status'], action))
                if not status:
                    raise StoreError(409, 'Invalid consultation transition.')
                if status == 'declined':
                    db.execute("UPDATE consultations SET status=?, reviewer=NULL, updated=? WHERE id=?", (status, now, cid))
                else:
                    db.execute('UPDATE consultations SET status=?, review=?, updated=? WHERE id=?', (status, review if status=='reviewed' else '', now, cid))
            return self.public(db.execute('SELECT * FROM consultations WHERE id=?', (cid,)).fetchone())
