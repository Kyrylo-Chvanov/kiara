import re
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from enum import StrEnum
from os import environ
from pathlib import Path

from pydantic import BaseModel, Field

DEFAULT_DB_PATH = Path(__file__).parent / "incidents.db"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS incidents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    description TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
)
"""


class Category(StrEnum):
    LOST_OR_STOLEN_CARD = "lost_or_stolen_card"
    CARD_PROBLEM = "card_problem"
    UNRECOGNIZED_CHARGE = "unrecognized_charge"
    TRANSFER_PROBLEM = "transfer_problem"
    ACCESS_PROBLEM = "access_problem"


class Status(StrEnum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"


class NewIncident(BaseModel):
    category: Category
    description: str = Field(min_length=5, max_length=500)


class Incident(NewIncident):
    number: str = Field(pattern=r"^INC-\d{6}$")
    status: Status
    created_at: datetime


def format_number(incident_id: int) -> str:
    return f"INC-{incident_id:06d}"


def parse_number(number: str) -> int | None:
    match = re.fullmatch(r"INC-(\d{6})", number.strip().upper())
    return int(match.group(1)) if match else None


class IncidentStore:
    def __init__(self, path: Path | str | None = None) -> None:
        self.path = Path(path or environ.get("KIARA_DB_PATH") or DEFAULT_DB_PATH)
        with self._connect() as connection:
            connection.execute(_SCHEMA)

    def create(self, new: NewIncident) -> Incident:
        created_at = datetime.now(UTC)
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO incidents (category, description, status, created_at) VALUES (?, ?, ?, ?)",
                (new.category, new.description, Status.OPEN, created_at.isoformat()),
            )
            incident_id = cursor.lastrowid
        return Incident(
            number=format_number(incident_id),
            status=Status.OPEN,
            created_at=created_at,
            **new.model_dump(),
        )

    def get(self, number: str) -> Incident | None:
        incident_id = parse_number(number)
        if incident_id is None:
            return None
        with self._connect() as connection:
            row = connection.execute(
                "SELECT category, description, status, created_at FROM incidents WHERE id = ?",
                (incident_id,),
            ).fetchone()
        if row is None:
            return None
        category, description, status, created_at = row
        return Incident(
            number=format_number(incident_id),
            category=category,
            description=description,
            status=status,
            created_at=datetime.fromisoformat(created_at),
        )

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path)
        try:
            with connection:
                yield connection
        finally:
            connection.close()
