import sqlite3

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from backend.core.models import AdministrativeCase


DB_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "pratica.db"
)


def init_database() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS cases (
                id TEXT PRIMARY KEY,
                payload TEXT NOT NULL
            )
        """)

        connection.commit()


def save_case(
    case: AdministrativeCase,
) -> AdministrativeCase:

    case.updated_at = datetime.now(timezone.utc)

    with closing(sqlite3.connect(DB_PATH)) as connection:
        connection.execute(
            """
            INSERT INTO cases (id, payload)
            VALUES (?, ?)
            ON CONFLICT(id) DO UPDATE SET
                payload = excluded.payload
            """,
            (case.id, case.model_dump_json()),
        )

        connection.commit()

    return case


def get_case(case_id: str) -> AdministrativeCase | None:

    with closing(sqlite3.connect(DB_PATH)) as connection:
        row = connection.execute(
            "SELECT payload FROM cases WHERE id = ?",
            (case_id,),
        ).fetchone()

    if row is None:
        return None

    return AdministrativeCase.model_validate_json(row[0])


def list_cases() -> list[AdministrativeCase]:

    with closing(sqlite3.connect(DB_PATH)) as connection:
        rows = connection.execute(
            "SELECT payload FROM cases"
        ).fetchall()

    cases = [
        AdministrativeCase.model_validate_json(row[0])
        for row in rows
    ]

    return sorted(
        cases,
        key=lambda case: case.updated_at,
        reverse=True,
    )