from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel, Field

from kiara.database import connect, db_path

_SCHEMA = """
CREATE TABLE IF NOT EXISTS handoffs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    user_id TEXT NOT NULL,
    reason TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    attended_at TEXT
)
"""

_COLUMNS = "id, session_id, user_id, reason, status, created_at, attended_at"


class HandoffStatus(StrEnum):
    QUEUED = "queued"
    ATTENDED = "attended"


class Handoff(BaseModel):
    number: str = Field(pattern=r"^HO-\d{6}$")
    session_id: str
    user_id: str
    reason: str = Field(min_length=1, max_length=300)
    status: HandoffStatus
    created_at: datetime
    attended_at: datetime | None = None


def format_number(handoff_id: int) -> str:
    return f"HO-{handoff_id:06d}"


def _from_row(row: tuple) -> Handoff:
    handoff_id, session_id, user_id, reason, status, created_at, attended_at = row
    return Handoff(
        number=format_number(handoff_id),
        session_id=session_id,
        user_id=user_id,
        reason=reason,
        status=status,
        created_at=datetime.fromisoformat(created_at),
        attended_at=datetime.fromisoformat(attended_at) if attended_at else None,
    )


class HandoffQueue:
    def __init__(self, path: Path | str | None = None) -> None:
        self.path = Path(path) if path else db_path()
        with connect(self.path) as connection:
            connection.execute(_SCHEMA)

    def add(self, *, session_id: str, user_id: str, reason: str) -> Handoff:
        with connect(self.path) as connection:
            row = connection.execute(
                f"SELECT {_COLUMNS} FROM handoffs WHERE session_id = ? AND status = ?",
                (session_id, HandoffStatus.QUEUED),
            ).fetchone()
            if row is not None:
                return _from_row(row)
            cursor = connection.execute(
                "INSERT INTO handoffs (session_id, user_id, reason, status, created_at) VALUES (?, ?, ?, ?, ?)",
                (session_id, user_id, reason, HandoffStatus.QUEUED, datetime.now(UTC).isoformat()),
            )
            row = connection.execute(
                f"SELECT {_COLUMNS} FROM handoffs WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
        return _from_row(row)

    def list(self) -> list[Handoff]:
        with connect(self.path) as connection:
            rows = connection.execute(
                f"SELECT {_COLUMNS} FROM handoffs ORDER BY status = ?, id",
                (HandoffStatus.ATTENDED,),
            ).fetchall()
        return [_from_row(row) for row in rows]

    def attend(self, number: str) -> Handoff | None:
        if not number.startswith("HO-") or not number[3:].isdigit():
            return None
        handoff_id = int(number[3:])
        with connect(self.path) as connection:
            connection.execute(
                "UPDATE handoffs SET status = ?, attended_at = ? WHERE id = ? AND status = ?",
                (HandoffStatus.ATTENDED, datetime.now(UTC).isoformat(), handoff_id, HandoffStatus.QUEUED),
            )
            row = connection.execute(f"SELECT {_COLUMNS} FROM handoffs WHERE id = ?", (handoff_id,)).fetchone()
        return _from_row(row) if row else None
