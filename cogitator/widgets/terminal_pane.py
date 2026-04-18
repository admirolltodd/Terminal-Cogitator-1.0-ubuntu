"""TerminalPane — renders a PTY session as a Textual widget."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from textual.app import ComposeResult
from textual.events import Key, MouseMove, Resize
from textual.message import Message
from textual.reactive import reactive
from textual.widget import Widget

from cogitator.pty.screen import CommandBoundary
from cogitator.pty.session import PtySession

if TYPE_CHECKING:
    pass


class TerminalPane(Widget):
    """One terminal pane backed by a PtySession.

    Renders the pyte screen as Rich text, forwards key events to the PTY,
    and posts CommandCompleted messages when OSC 133;D is received.
    """

    DEFAULT_CSS = """
    TerminalPane {
        width: 1fr;
        height: 1fr;
    }
    """

    pane_id: reactive[str] = reactive("")
    _command_history: list[str] = []

    class CommandCompleted(Message):
        def __init__(self, boundary: CommandBoundary, pane_id: str) -> None:
            super().__init__()
            self.boundary = boundary
            self.pane_id = pane_id

    class OutputReceived(Message):
        def __init__(self, chunk: str, pane_id: str) -> None:
            super().__init__()
            self.chunk = chunk
            self.pane_id = pane_id

    def __init__(self, session: PtySession, pane_id: str, **kwargs) -> None:
        super().__init__(**kwargs)
        self._session = session
        self.pane_id = pane_id
        self._read_task: asyncio.Task | None = None

    def on_mount(self) -> None:
        self._session.on_command_boundary(self._handle_boundary)
        self._read_task = asyncio.create_task(self._read_loop())

    def on_unmount(self) -> None:
        if self._read_task:
            self._read_task.cancel()
        asyncio.create_task(self._session.terminate())

    def render(self):
        return self._session.screen.to_rich_text()

    async def on_key(self, event: Key) -> None:
        event.stop()
        char = event.character
        if char is not None:
            await self._session.write(char)
        else:
            # Map special keys
            key_map = {
                "enter":     "\r",
                "backspace": "\x7f",
                "delete":    "\x1b[3~",
                "up":        "\x1b[A",
                "down":      "\x1b[B",
                "right":     "\x1b[C",
                "left":      "\x1b[D",
                "home":      "\x1b[H",
                "end":       "\x1b[F",
                "pageup":    "\x1b[5~",
                "pagedown":  "\x1b[6~",
                "tab":       "\t",
                "escape":    "\x1b",
                "ctrl+c":    "\x03",
                "ctrl+d":    "\x04",
                "ctrl+z":    "\x1a",
                "ctrl+l":    "\x0c",
                "ctrl+a":    "\x01",
                "ctrl+e":    "\x05",
                "ctrl+u":    "\x15",
                "ctrl+k":    "\x0b",
                "ctrl+w":    "\x17",
                "ctrl+r":    "\x12",
                "f1":        "\x1bOP",
                "f2":        "\x1bOQ",
                "f3":        "\x1bOR",
                "f4":        "\x1bOS",
            }
            seq = key_map.get(event.key)
            if seq:
                await self._session.write(seq)

    async def on_resize(self, event: Resize) -> None:
        cols = event.size.width
        rows = event.size.height
        await self._session.resize(cols, rows)
        self.refresh()

    def _handle_boundary(self, boundary: CommandBoundary) -> None:
        if boundary.command_text:
            self._command_history.append(boundary.command_text)
            if len(self._command_history) > 100:
                self._command_history = self._command_history[-100:]
        self.post_message(self.CommandCompleted(boundary, self.pane_id))

    async def _read_loop(self) -> None:
        """Read loop: feed PTY output to pyte screen, refresh on each chunk."""
        async def on_data(data: str) -> None:
            self._session.feed(data)
            self.post_message(self.OutputReceived(data, self.pane_id))
            self.refresh()

        await self._session.process.read_loop(on_data)

    def get_cwd(self) -> str:
        return self._session.screen._cwd or ""

    def get_history(self) -> list[str]:
        return self._command_history[-20:]
