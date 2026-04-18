"""Tests for session persistence layer."""

import asyncio
import tempfile
from pathlib import Path

import pytest
import pytest_asyncio

from cogitator.persistence.db import Database
from cogitator.persistence.models import CommandBlockRecord, SessionRecord
from cogitator.persistence.session_store import SessionStore


@pytest.fixture
async def store(tmp_path):
    db = Database(tmp_path / "test.db")
    await db.initialize()
    return SessionStore(db)


@pytest.mark.asyncio
async def test_create_and_retrieve_session(store):
    rec = await store.create_session("test-session")
    assert rec.id
    assert rec.name == "test-session"
    assert rec.is_active

    retrieved = await store.get_session(rec.id)
    assert retrieved is not None
    assert retrieved.id == rec.id


@pytest.mark.asyncio
async def test_save_and_list_blocks(store):
    session = await store.create_session()
    block = CommandBlockRecord(
        session_id=session.id,
        pane_id="pane-1",
        command_text="ls -la",
        output_text="total 0",
        exit_code=0,
        started_at=1000.0,
        duration_ms=15,
    )
    await store.save_command_block(block)
    blocks = await store.get_blocks_for_session(session.id)
    assert len(blocks) == 1
    assert blocks[0].command_text == "ls -la"


@pytest.mark.asyncio
async def test_take_and_list_snapshots(store):
    session = await store.create_session()
    snap = await store.take_snapshot(
        session_id=session.id,
        workspace_json='{"panes": ["p1"]}',
        block_count=5,
        thumbnail_text="ls -la",
    )
    snapshots = await store.get_snapshots(session.id)
    assert len(snapshots) == 1
    assert snapshots[0].block_count == 5


@pytest.mark.asyncio
async def test_mark_session_inactive(store):
    rec = await store.create_session()
    assert rec.is_active
    await store.mark_session_inactive(rec.id)
    updated = await store.get_session(rec.id)
    assert not updated.is_active


@pytest.mark.asyncio
async def test_get_last_active_session(store):
    s1 = await store.create_session("first")
    s2 = await store.create_session("second")
    last = await store.get_last_active_session()
    assert last is not None
    assert last.id in (s1.id, s2.id)
