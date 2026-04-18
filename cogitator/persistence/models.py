"""Dataclass models matching the sessions.db SQLite schema."""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field


@dataclass
class SessionRecord:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    created_at: float = field(default_factory=time.time)
    last_active_at: float = field(default_factory=time.time)
    workspace_json: str = "{}"
    is_active: bool = False
    metadata_json: str = "{}"


@dataclass
class CommandBlockRecord:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str = ""
    pane_id: str = ""
    sequence_num: int = 0
    command_text: str = ""
    output_text: str = ""
    output_ansi: str = ""
    exit_code: int = 0
    cwd: str = ""
    started_at: float = field(default_factory=time.time)
    duration_ms: int = 0


@dataclass
class SnapshotRecord:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str = ""
    taken_at: float = field(default_factory=time.time)
    label: str = ""
    workspace_json: str = "{}"
    block_count: int = 0
    thumbnail_text: str = ""
