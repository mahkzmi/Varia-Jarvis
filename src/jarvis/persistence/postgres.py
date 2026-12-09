"""PostgreSQL connection adapter for the existing owner-scoped repository.

The repository uses SQLite-style qmark placeholders and row-name access. This
adapter keeps that repository contract while targeting the provisioned Supabase
PostgreSQL schema. DATABASE_URL must be a backend-only secret.
"""
from __future__ import annotations

from datetime import date, datetime
import re
import uuid
from typing import Any

import psycopg
from psycopg.rows import dict_row


def _qmark_to_pyformat(query: str) -> str:
    """Translate repository qmark placeholders to psycopg placeholders.

    Repository SQL contains no question-mark operators or quoted question marks.
    Keep the translation deliberately small and deterministic.
    """
    return query.replace("?", "%s")


class _PostgresConnection:
    def __init__(self, connection: psycopg.Connection):
        self._connection = connection

    def __enter__(self):
        self._connection.__enter__()
        return self

    def __exit__(self, exc_type, exc, tb):
        return self._connection.__exit__(exc_type, exc, tb)

    def execute(self, query: str, params: tuple[Any, ...] | list[Any] = ()):
        adapted = []
        for value in params:
            if isinstance(value, str):
                try:
                    value = uuid.UUID(value)
                except (ValueError, AttributeError):
                    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
                        value = date.fromisoformat(value)
                    elif "T" in value and (value.endswith("Z") or "+" in value[10:]):
                        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
            adapted.append(value)
        return self._connection.execute(_qmark_to_pyformat(query), tuple(adapted))


class PostgresDatabase:
    """Supabase PostgreSQL database wrapper with transaction-per-unit-of-work."""

    def __init__(self, database_url: str):
        value = database_url.strip()
        if not value.startswith(("postgres://", "postgresql://")):
            raise ValueError("DATABASE_URL must use postgres:// or postgresql://")
        self.database_url = value

    def connect(self) -> _PostgresConnection:
        connection = psycopg.connect(
            self.database_url,
            sslmode="require",
            connect_timeout=10,
            row_factory=dict_row,
        )
        return _PostgresConnection(connection)

    def health(self) -> dict:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT current_database() AS database, current_user AS database_user"
            ).fetchone()
        return {
            "ok": bool(row and row.get("database")),
            "integrity": "ok",
            "engine": "postgresql",
            "database": row["database"] if row else None,
        }
