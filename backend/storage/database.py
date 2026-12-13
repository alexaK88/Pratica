import sqlite3

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from collections.abc import Callable

from backend.core.models import AdministrativeCase


DB_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "pratica.db"
)



# Pratica session-scoped storage
import sqlite3 as _owned_sqlite
from contextlib import closing as _owned_closing
from datetime import datetime as _owned_datetime, timezone as _owned_timezone
from collections.abc import Callable as _OwnedCallable
from backend.core.session_context import current_owner

def init_database() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with _owned_closing(_owned_sqlite.connect(DB_PATH)) as connection, connection:
        connection.execute('BEGIN IMMEDIATE')
        connection.execute("""CREATE TABLE IF NOT EXISTS cases (
            id TEXT PRIMARY KEY, payload TEXT NOT NULL,
            owner_id TEXT NOT NULL DEFAULT 'local')""")
        columns = {row[1] for row in connection.execute('PRAGMA table_info(cases)')}
        if 'owner_id' not in columns:
            connection.execute("ALTER TABLE cases ADD COLUMN owner_id TEXT NOT NULL DEFAULT 'local'")
        connection.execute('CREATE INDEX IF NOT EXISTS idx_cases_owner ON cases(owner_id)')


def save_case(case: AdministrativeCase) -> AdministrativeCase:
    case.updated_at = _owned_datetime.now(_owned_timezone.utc)
    with _owned_closing(_owned_sqlite.connect(DB_PATH)) as connection, connection:
        cursor = connection.execute('''INSERT INTO cases(id, payload, owner_id) VALUES (?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET payload=excluded.payload
            WHERE cases.owner_id=excluded.owner_id''',
            (case.id, case.model_dump_json(), current_owner.get()))
        if cursor.rowcount != 1:
            raise PermissionError('Case ownership mismatch.')
    return case


def get_case(case_id: str) -> AdministrativeCase | None:
    with _owned_closing(_owned_sqlite.connect(DB_PATH)) as connection:
        row = connection.execute('SELECT payload FROM cases WHERE id=? AND owner_id=?',
                                 (case_id, current_owner.get())).fetchone()
    return AdministrativeCase.model_validate_json(row[0]) if row else None


def list_cases() -> list[AdministrativeCase]:
    with _owned_closing(_owned_sqlite.connect(DB_PATH)) as connection:
        rows = connection.execute('SELECT payload FROM cases WHERE owner_id=?', (current_owner.get(),)).fetchall()
    return sorted((AdministrativeCase.model_validate_json(row[0]) for row in rows),
                  key=lambda case: case.updated_at, reverse=True)

def update_case(case_id: str, updater: _OwnedCallable[[AdministrativeCase], AdministrativeCase]) -> AdministrativeCase | None:
    with _owned_closing(_owned_sqlite.connect(DB_PATH)) as connection, connection:
        connection.execute('BEGIN IMMEDIATE')
        owner_id = current_owner.get()
        row = connection.execute('SELECT payload FROM cases WHERE id=? AND owner_id=?', (case_id, owner_id)).fetchone()
        if row is None:
            return None
        case = updater(AdministrativeCase.model_validate_json(row[0]))
        if not isinstance(case, AdministrativeCase) or case.id != case_id:
            raise ValueError('Updater must return the original case identifier.')
        case.updated_at = _owned_datetime.now(_owned_timezone.utc)
        connection.execute('UPDATE cases SET payload=? WHERE id=? AND owner_id=?',
                           (case.model_dump_json(), case_id, owner_id))
        return case


def create_linked_case(parent_id: str, builder):
    """Atomically create an owned child and update the owned parent.

    Builder receives the parent and a transaction-local ownership-filtered lookup.
    Returning an existing linked child is supported and does not rewrite either case.
    """
    with _owned_closing(_owned_sqlite.connect(DB_PATH)) as connection, connection:
        connection.execute('BEGIN IMMEDIATE')
        owner_id = current_owner.get()
        def lookup(case_id):
            row=connection.execute('SELECT payload FROM cases WHERE id=? AND owner_id=?',(case_id,owner_id)).fetchone()
            return AdministrativeCase.model_validate_json(row[0]) if row else None
        parent=lookup(parent_id)
        if parent is None: return None
        child, created=builder(parent,lookup)
        if created:
            now=_owned_datetime.now(_owned_timezone.utc)
            child.updated_at=parent.updated_at=now
            connection.execute('INSERT INTO cases(id,payload,owner_id) VALUES (?,?,?)',(child.id,child.model_dump_json(),owner_id))
            connection.execute('UPDATE cases SET payload=? WHERE id=? AND owner_id=?',(parent.model_dump_json(),parent.id,owner_id))
        return parent,child
