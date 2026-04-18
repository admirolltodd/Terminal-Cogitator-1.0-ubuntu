"""CRUD operations and snapshot logic for session persistence."""

from __future__ import annotations

import json
import time
from pathlib import Path

from cogitator.persistence.db import Database
from cogitator.persistence.models import CommandBlockRecord, SessionRecord, SnapshotRecord


class SessionStore:
    """High-level API over the Database for session management."""

    def __init__(self, db: Database) -> None:
        self._db = db
        self._pane_sequence: dict[str, int] = {}

    # ── Sessions ──────────────────────────────────────────────────────────

    async def create_session(self, name: str = "") -> SessionRecord:
        rec = SessionRecord(name=name, is_active=True)
        await self._db.execute(
            "INSERT INTO sessions (id, name, created_at, last_active_at, workspace_json, "
            "is_active, metadata_json) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (rec.id, rec.name, rec.created_at, rec.last_active_at,
             rec.workspace_json, int(rec.is_active), rec.metadata_json),
        )
        return rec

    async def mark_session_inactive(self, session_id: str) -> None:
        await self._db.execute(
            "UPDATE sessions SET is_active=0, last_active_at=? WHERE id=?",
            (time.time(), session_id),
        )

    async def update_workspace_json(self, session_id: str, workspace_json: str) -> None:
        await self._db.execute(
            "UPDATE sessions SET workspace_json=?, last_active_at=? WHERE id=?",
            (workspace_json, time.time(), session_id),
        )

    async def get_last_active_session(self) -> SessionRecord | None:
        row = await self._db.fetchone(
            "SELECT * FROM sessions ORDER BY last_active_at DESC LIMIT 1"
        )
        if row:
            return self._row_to_session(row)
        return None

    async def get_session(self, session_id: str) -> SessionRecord | None:
        row = await self._db.fetchone(
            "SELECT * FROM sessions WHERE id=?", (session_id,)
        )
        return self._row_to_session(row) if row else None

    # ── Command blocks ────────────────────────────────────────────────────

    async def save_command_block(self, rec: CommandBlockRecord) -> None:
        seq = self._pane_sequence.get(f"{rec.session_id}:{rec.pane_id}", 0) + 1
        self._pane_sequence[f"{rec.session_id}:{rec.pane_id}"] = seq
        await self._db.execute(
            "INSERT OR IGNORE INTO command_blocks "
            "(id, session_id, pane_id, sequence_num, command_text, output_text, "
            "output_ansi, exit_code, cwd, started_at, duration_ms) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (rec.id, rec.session_id, rec.pane_id, seq, rec.command_text,
             rec.output_text, rec.output_ansi, rec.exit_code, rec.cwd,
             rec.started_at, rec.duration_ms),
        )

    async def get_blocks_for_session(self, session_id: str) -> list[CommandBlockRecord]:
        rows = await self._db.fetchall(
            "SELECT * FROM command_blocks WHERE session_id=? ORDER BY sequence_num ASC",
            (session_id,),
        )
        return [self._row_to_block(r) for r in rows]

    # ── Snapshots ─────────────────────────────────────────────────────────

    async def take_snapshot(
        self,
        session_id: str,
        workspace_json: str,
        block_count: int,
        thumbnail_text: str = "",
        label: str = "",
    ) -> SnapshotRecord:
        rec = SnapshotRecord(
            session_id=session_id,
            workspace_json=workspace_json,
            block_count=block_count,
            thumbnail_text=thumbnail_text,
            label=label,
        )
        await self._db.execute(
            "INSERT INTO snapshots (id, session_id, taken_at, label, workspace_json, "
            "block_count, thumbnail_text) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (rec.id, rec.session_id, rec.taken_at, rec.label, rec.workspace_json,
             rec.block_count, rec.thumbnail_text),
        )
        return rec

    async def get_snapshots(self, session_id: str) -> list[SnapshotRecord]:
        rows = await self._db.fetchall(
            "SELECT * FROM snapshots WHERE session_id=? ORDER BY taken_at DESC",
            (session_id,),
        )
        return [self._row_to_snapshot(r) for r in rows]

    async def get_blocks_up_to_snapshot(
        self, session_id: str, snapshot: SnapshotRecord
    ) -> list[CommandBlockRecord]:
        rows = await self._db.fetchall(
            "SELECT * FROM command_blocks WHERE session_id=? AND started_at<=? "
            "ORDER BY sequence_num ASC",
            (session_id, snapshot.taken_at),
        )
        return [self._row_to_block(r) for r in rows]

    # ── Helpers ───────────────────────────────────────────────────────────

    def _row_to_session(self, row) -> SessionRecord:
        return SessionRecord(
            id=row["id"],
            name=row["name"],
            created_at=row["created_at"],
            last_active_at=row["last_active_at"],
            workspace_json=row["workspace_json"],
            is_active=bool(row["is_active"]),
            metadata_json=row["metadata_json"],
        )

    def _row_to_block(self, row) -> CommandBlockRecord:
        return CommandBlockRecord(
            id=row["id"],
            session_id=row["session_id"],
            pane_id=row["pane_id"],
            sequence_num=row["sequence_num"],
            command_text=row["command_text"],
            output_text=row["output_text"],
            output_ansi=row["output_ansi"],
            exit_code=row["exit_code"],
            cwd=row["cwd"],
            started_at=row["started_at"],
            duration_ms=row["duration_ms"],
        )

    def _row_to_snapshot(self, row) -> SnapshotRecord:
        return SnapshotRecord(
            id=row["id"],
            session_id=row["session_id"],
            taken_at=row["taken_at"],
            label=row["label"],
            workspace_json=row["workspace_json"],
            block_count=row["block_count"],
            thumbnail_text=row["thumbnail_text"],
        )
