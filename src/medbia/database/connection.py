# database/connection.py

import sqlite3

from pathlib import Path

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.pool import ConnectionPoolEntry


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————

PROJECT_ROOT: Path = Path(__file__).resolve().parents[3]
DATABASE_PATH: Path = (PROJECT_ROOT / "database" / "MeDBia.db")

DATABASE_URL: str = f"sqlite:///{DATABASE_PATH.as_posix()}"


def create_database_engine() -> Engine:
    engine: Engine = create_engine(
        DATABASE_URL,
        echo = False,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection: sqlite3.Connection, connection_record: ConnectionPoolEntry) -> None:
        cursor: sqlite3.Cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys = ON")
        cursor.close()

    return engine


# ——————————————————————————————————————————————————————————————————————————————————————————————————————————————————————
