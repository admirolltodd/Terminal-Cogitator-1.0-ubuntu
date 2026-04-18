"""Tests for PTY screen OSC 133 parsing."""

import pytest
from cogitator.pty.screen import (
    CogitatorScreen,
    CogitatorStream,
    CommandBoundary,
    _strip_ansi,
)


def test_strip_ansi_removes_escape_codes():
    text = "\x1b[32mHello\x1b[0m World"
    assert _strip_ansi(text) == "Hello World"


def test_strip_ansi_removes_osc():
    text = "\x1b]133;A\x07Prompt$ "
    assert _strip_ansi(text) == "Prompt$ "


def test_screen_initializes():
    screen = CogitatorScreen(80, 24)
    assert screen.columns == 80
    assert screen.lines == 24
    assert not screen.in_alternate_screen


def test_osc_133_command_boundary():
    """Test that feeding OSC 133 A/B/C/D sequences produces a boundary."""
    screen = CogitatorScreen(80, 24)
    stream = CogitatorStream(screen)

    boundaries = []
    screen.on_command_boundary = boundaries.append

    # Simulate: prompt shown (A), user types (B), command sent (C),
    # some output, then command done (D;0)
    stream.feed("\x1b]133;A\x07")  # prompt start
    stream.feed("\x1b]133;B\x07")  # command start
    screen.set_command_text("ls -la")
    stream.feed("\x1b]133;C\x07")  # pre-exec
    stream.feed("total 0\n-rw-r--r-- 1 user user 0 Jan 1 file.txt\n")
    stream.feed("\x1b]133;D;0\x07")  # command end exit:0

    assert len(boundaries) == 1
    b = boundaries[0]
    assert b.command_text == "ls -la"
    assert b.exit_code == 0
    assert b.succeeded


def test_osc_133_captures_nonzero_exit():
    screen = CogitatorScreen(80, 24)
    stream = CogitatorStream(screen)
    boundaries = []
    screen.on_command_boundary = boundaries.append

    screen.set_command_text("false")
    stream.feed("\x1b]133;C\x07")
    stream.feed("\x1b]133;D;1\x07")

    assert len(boundaries) == 1
    assert boundaries[0].exit_code == 1
    assert not boundaries[0].succeeded


def test_alternate_screen_detection():
    screen = CogitatorScreen(80, 24)
    assert not screen.in_alternate_screen
    screen.set_mode(1049)
    assert screen.in_alternate_screen
    screen.reset_mode(1049)
    assert not screen.in_alternate_screen


def test_command_boundary_duration():
    b = CommandBoundary(
        command_text="sleep 1",
        output_lines=[],
        exit_code=0,
        started_at=1000.0,
        ended_at=1001.5,
    )
    assert b.duration_ms == 1500


def test_multiple_boundaries_sequential():
    screen = CogitatorScreen(80, 24)
    stream = CogitatorStream(screen)
    boundaries = []
    screen.on_command_boundary = boundaries.append

    for cmd in ("ls", "pwd", "whoami"):
        screen.set_command_text(cmd)
        stream.feed("\x1b]133;C\x07")
        stream.feed(f"{cmd} output\n")
        stream.feed("\x1b]133;D;0\x07")

    assert len(boundaries) == 3
    assert [b.command_text for b in boundaries] == ["ls", "pwd", "whoami"]
