from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Union

SCHEMA_VERSION = 2

_SCHEMA = r"""
CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS farms (
    id TEXT PRIMARY KEY,
    owner_id TEXT NOT NULL,
    name TEXT NOT NULL,
    location_name TEXT,
    latitude REAL,
    longitude REAL,
    crop TEXT,
    cultivar TEXT,
    profile_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    archived_at TEXT,
    UNIQUE(owner_id, id),
    CHECK(latitude IS NULL OR (latitude >= -90 AND latitude <= 90)),
    CHECK(longitude IS NULL OR (longitude >= -180 AND longitude <= 180))
);
CREATE INDEX IF NOT EXISTS idx_farms_owner_updated ON farms(owner_id, updated_at DESC);
CREATE TABLE IF NOT EXISTS irrigation_events (
    id TEXT PRIMARY KEY,
    owner_id TEXT NOT NULL,
    farm_id TEXT NOT NULL,
    occurred_at TEXT NOT NULL,
    net_depth_mm REAL,
    gross_depth_mm REAL,
    volume_liters REAL,
    duration_minutes REAL,
    method TEXT,
    notes TEXT,
    source TEXT NOT NULL DEFAULT 'user',
    created_at TEXT NOT NULL,
    FOREIGN KEY(owner_id, farm_id) REFERENCES farms(owner_id, id) ON DELETE CASCADE,
    CHECK(net_depth_mm IS NULL OR net_depth_mm >= 0),
    CHECK(gross_depth_mm IS NULL OR gross_depth_mm >= 0),
    CHECK(volume_liters IS NULL OR volume_liters >= 0),
    CHECK(duration_minutes IS NULL OR duration_minutes >= 0)
);
CREATE INDEX IF NOT EXISTS idx_irrigation_farm_date ON irrigation_events(owner_id, farm_id, occurred_at DESC);
CREATE TABLE IF NOT EXISTS soil_observations (
    id TEXT PRIMARY KEY,
    owner_id TEXT NOT NULL,
    farm_id TEXT NOT NULL,
    observed_at TEXT NOT NULL,
    theta_vwc REAL,
    depletion_mm REAL,
    ec_ds_m REAL,
    ec_basis TEXT,
    measurement_depth_cm REAL,
    sensor_or_method TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY(owner_id, farm_id) REFERENCES farms(owner_id, id) ON DELETE CASCADE,
    CHECK(theta_vwc IS NULL OR (theta_vwc >= 0 AND theta_vwc <= 1)),
    CHECK(depletion_mm IS NULL OR depletion_mm >= 0),
    CHECK(ec_ds_m IS NULL OR ec_ds_m >= 0),
    CHECK(ec_basis IS NULL OR ec_basis IN ('ECw','ECe','unknown')),
    CHECK(measurement_depth_cm IS NULL OR measurement_depth_cm > 0)
);
CREATE INDEX IF NOT EXISTS idx_soil_farm_date ON soil_observations(owner_id, farm_id, observed_at DESC);
CREATE TABLE IF NOT EXISTS irrigation_plans (
    id TEXT PRIMARY KEY,
    owner_id TEXT NOT NULL,
    farm_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'proposed',
    inputs_json TEXT NOT NULL,
    results_json TEXT NOT NULL,
    assumptions_json TEXT NOT NULL DEFAULT '{}',
    FOREIGN KEY(owner_id, farm_id) REFERENCES farms(owner_id, id) ON DELETE CASCADE,
    CHECK(status IN ('proposed','accepted','completed','cancelled','superseded')),
    CHECK(end_date >= start_date)
);
CREATE INDEX IF NOT EXISTS idx_plans_farm_created ON irrigation_plans(owner_id, farm_id, created_at DESC);
CREATE TABLE IF NOT EXISTS audit_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id TEXT NOT NULL,
    farm_id TEXT,
    event_type TEXT NOT NULL,
    entity_id TEXT,
    details_json TEXT NOT NULL DEFAULT '{}',
    occurred_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audit_owner_time ON audit_events(owner_id, occurred_at DESC);
"""

class _ClosingConnection(sqlite3.Connection):
    def execute(self, sql, parameters=()):
        # PostgreSQL JSONB casts are ignored by SQLite in the shared repository SQL.
        return super().execute(sql.replace("?::jsonb", "?"), parameters)

    def __exit__(self, exc_type, exc, tb):
        try:
            return super().__exit__(exc_type, exc, tb)
        finally:
            self.close()

class Database:
    """SQLite database wrapper. Pass a file path for persistence; ':memory:' for tests."""
    def __init__(self, path: Union[str, Path]):
        self.path = str(path)
        if self.path != ':memory:':
            Path(self.path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=15, isolation_level=None, factory=_ClosingConnection)
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA foreign_keys = ON')
        conn.execute('PRAGMA busy_timeout = 15000')
        if self.path != ':memory:':
            conn.execute('PRAGMA journal_mode = WAL')
            conn.execute('PRAGMA synchronous = NORMAL')
        return conn

    def initialize(self) -> None:
        with self.connect() as conn:
            conn.executescript(_SCHEMA)
            conn.execute('INSERT OR IGNORE INTO schema_migrations(version) VALUES (1)')
            columns = {row['name'] for row in conn.execute('PRAGMA table_info(soil_observations)').fetchall()}
            if 'ec_basis' not in columns:
                conn.execute(
                    "ALTER TABLE soil_observations ADD COLUMN ec_basis TEXT "
                    "CHECK(ec_basis IS NULL OR ec_basis IN ('ECw','ECe','unknown'))"
                )
            conn.execute('INSERT OR IGNORE INTO schema_migrations(version) VALUES (?)', (SCHEMA_VERSION,))

    def health(self) -> dict:
        with self.connect() as conn:
            integrity = conn.execute('PRAGMA integrity_check').fetchone()[0]
            version = conn.execute('SELECT MAX(version) FROM schema_migrations').fetchone()[0]
        return {'ok': integrity == 'ok', 'integrity': integrity, 'schema_version': version}
