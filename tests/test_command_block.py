"""Tests for CommandBlock and semantic highlighting."""

import pytest
from cogitator.highlighting.semantic_highlighter import SemanticHighlighter, SemanticToken
from cogitator.pty.screen import CommandBoundary
from cogitator.persistence.models import CommandBlockRecord


def make_boundary(cmd="ls", exit_code=0, output=""):
    return CommandBoundary(
        command_text=cmd,
        output_lines=output.splitlines(),
        exit_code=exit_code,
        started_at=1000.0,
        ended_at=1000.05,
    )


def test_command_boundary_output_text():
    b = make_boundary(output="line1\nline2\nline3")
    assert b.output_text == "line1\nline2\nline3"


def test_command_boundary_succeeded():
    assert make_boundary(exit_code=0).succeeded
    assert not make_boundary(exit_code=1).succeeded


def test_semantic_highlighter_detects_url():
    h = SemanticHighlighter()
    text = "See https://example.com for details"
    tokens = h._find_tokens(text)
    url_tokens = [t for t in tokens if t.kind == "url"]
    assert len(url_tokens) == 1
    assert url_tokens[0].value == "https://example.com"


def test_semantic_highlighter_detects_git_sha():
    h = SemanticHighlighter()
    text = "Commit abc1234def5678 was the last good one"
    tokens = h._find_tokens(text)
    sha_tokens = [t for t in tokens if t.kind == "git_sha"]
    assert len(sha_tokens) >= 1
    assert any("abc1234" in t.value for t in sha_tokens)


def test_semantic_highlighter_highlight_returns_rich_text():
    from rich.text import Text
    h = SemanticHighlighter()
    result = h.highlight("Hello world, see https://example.com")
    assert isinstance(result, Text)
    assert "Hello world" in result.plain


def test_command_block_record_model():
    rec = CommandBlockRecord(
        session_id="sess-1",
        pane_id="pane-1",
        command_text="git status",
        output_text="On branch main",
        exit_code=0,
        started_at=1000.0,
        duration_ms=42,
    )
    assert rec.id  # auto-generated UUID
    assert rec.command_text == "git status"
    assert rec.exit_code == 0
