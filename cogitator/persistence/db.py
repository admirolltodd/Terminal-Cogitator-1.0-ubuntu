"""Async-compatible SQLite connection for Terminal Cogitator."""

from __future__ import annotations

import asyncio
import sqlite3
from pathlib import Path
from typing import Any


_SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_version (
    version     INTEGER PRIMARY KEY,
    applied_at  REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    id              TEXT PRIMARY KEY,
    name            TEXT NOT NULL DEFAULT '',
    created_at      REAL NOT NULL,
    last_active_at  REAL NOT NULL,
    workspace_json  TEXT NOT NULL DEFAULT '{}',
    is_active       INTEGER NOT NULL DEFAULT 0,
    metadata_json   TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS command_blocks (
    id              TEXT PRIMARY KEY,
    session_id      TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    pane_id         TEXT NOT NULL,
    sequence_num    INTEGER NOT NULL,
    command_text    TEXT NOT NULL DEFAULT '',
    output_text     TEXT NOT NULL DEFAULT '',
    output_ansi     TEXT NOT NULL DEFAULT '',
    exit_code       INTEGER NOT NULL DEFAULT 0,
    cwd             TEXT NOT NULL DEFAULT '',
    started_at      REAL NOT NULL,
    duration_ms     INTEGER NOT NULL DEFAULT 0,
    UNIQUE(session_id, pane_id, sequence_num)
);

CREATE TABLE IF NOT EXISTS snapshots (
    id              TEXT PRIMARY KEY,
    session_id      TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    taken_at        REAL NOT NULL,
    label           TEXT NOT NULL DEFAULT '',
    workspace_json  TEXT NOT NULL DEFAULT '{}',
    block_count     INTEGER NOT NULL DEFAULT 0,
    thumbnail_text  TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_blocks_session   ON command_blocks(session_id, sequence_num);
CREATE INDEX IF NOT EXISTS idx_snapshots_session ON snapshots(session_id, taken_at);
CREATE INDEX IF NOT EXISTS idx_sessions_active   ON sessions(is_active, last_active_at);
"""


class Database:
    """Async-compatible SQLite wrapper using run_in_executor for blocking calls."""

    def __init__(self, db_path: Path) -> None:
        self._path = db_path
        self._conn: sqlite3.Connection | None = None
        self._loop: asyncio.AbstractEventLoop | None = None

    async def initialize(self) -> None:
        self._loop = asyncio.get_event_loop()
        self._path.parent.mkdir(parents=True, exist_ok=True)
        await self._loop.run_in_executor(None, self._connect_and_migrate)

    def _connect_and_migrate(self) -> None:
        self._conn = sqlite3.connect(str(self._path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    async def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        return await self._loop.run_in_executor(None, self._execute, sql, params)

    def _execute(self, sql: str, params: tuple) -> sqlite3.Cursor:
        cur = self._conn.execute(sql, params)
        self._conn.commit()
        return cur

    async def executemany(self, sql: str, params: list[tuple]) -> None:
        await self._loop.run_in_executor(None, self._executemany, sql, params)

    def _executemany(self, sql: str, params: list[tuple]) -> None:
        self._conn.executemany(sql, params)
        self._conn.commit()

    async def fetchall(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        return await self._loop.run_in_executor(None, self._fetchall, sql, params)

    def _fetchall(self, sql: str, params: tuple) -> list[sqlite3.Row]:
        return self._conn.execute(sql, params).fetchall()

    async def fetchone(self, sql: str, params: tuple = ()) -> sqlite3.Row | None:
        return await self._loop.run_in_executor(None, self._fetchone, sql, params)

    def _fetchone(self, sql: str, params: tuple) -> sqlite3.Row | None:
        return self._conn.execute(sql, params).fetchone()

    async def close(self) -> None:
        if self._conn:
            await self._loop.run_in_executor(None, self._conn.close)
            self._conn = None
