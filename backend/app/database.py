import os
import sqlite3
from collections.abc import Generator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Protocol


class DatabaseConnection(Protocol):
    def execute(self, query: str, parameters: Sequence[object] = ()) -> Any: ...

    def commit(self) -> None: ...

    def close(self) -> None: ...


class _PostgresConnection:
    def __init__(self, connection: Any) -> None:
        self._connection = connection

    def execute(self, query: str, parameters: Sequence[object] = ()) -> Any:
        return self._connection.execute(query.replace("?", "%s"), parameters)

    def commit(self) -> None:
        self._connection.commit()

    def close(self) -> None:
        self._connection.close()


@contextmanager
def connect(database_path: Path) -> Generator[DatabaseConnection, None, None]:
    database_url = os.getenv("DATABASE_URL")
    if database_url:
        import psycopg
        from psycopg.rows import dict_row

        raw_connection = psycopg.connect(database_url, row_factory=dict_row)
        connection: DatabaseConnection = _PostgresConnection(raw_connection)
    else:
        database_path.parent.mkdir(parents=True, exist_ok=True)
        raw_connection = sqlite3.connect(database_path)
        raw_connection.row_factory = sqlite3.Row
        raw_connection.execute("PRAGMA foreign_keys = ON")
        connection = raw_connection
    try:
        yield connection
    finally:
        connection.close()


def initialize_database(database_path: Path) -> None:
    with connect(database_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS projects (
                id TEXT PRIMARY KEY,
                topic TEXT NOT NULL,
                target TEXT NOT NULL,
                tone TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                script_json TEXT
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS analytics_events (
                event_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                experiment_name TEXT NOT NULL,
                variant TEXT NOT NULL,
                event_type TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_analytics_events_experiment
            ON analytics_events (experiment_name, variant, event_type)
            """
        )
        connection.commit()
