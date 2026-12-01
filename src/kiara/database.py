import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from os import environ
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).parent / "kiara.db"


def db_path() -> Path:
    return Path(environ.get("KIARA_DB_PATH") or DEFAULT_DB_PATH)


@contextmanager
def connect(path: Path | None = None) -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(path or db_path())
    try:
        with connection:
            yield connection
    finally:
        connection.close()
