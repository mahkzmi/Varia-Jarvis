from __future__ import annotations

import pytest

from jarvis.persistence.postgres import PostgresDatabase, _qmark_to_pyformat


def test_qmark_placeholders_translate_for_psycopg():
    assert _qmark_to_pyformat("SELECT * FROM farms WHERE owner_id=? AND id=?") == (
        "SELECT * FROM farms WHERE owner_id=%s AND id=%s"
    )


def test_postgres_database_requires_postgres_url():
    with pytest.raises(ValueError, match="DATABASE_URL"):
        PostgresDatabase("sqlite:///tmp/test.db")


def test_postgres_database_accepts_supabase_connection_uri():
    database = PostgresDatabase("postgresql://user:password@db.example.supabase.co:5432/postgres")
    assert database.database_url.startswith("postgresql://")
