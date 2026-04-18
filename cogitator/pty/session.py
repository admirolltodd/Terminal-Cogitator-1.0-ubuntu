"""PtySession — binds PtyProcess + CogitatorScreen into a single unit."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from cogitator.pty.process import PtyProcess
from cogitator.pty.screen import CogitatorScreen, CogitatorStream, CommandBoundary


@dataclass
class PtySession:
    """Links one PtyProcess to one CogitatorScreen through a CogitatorStream.

    One PtySession per TerminalPane. Created by WorkspaceManager.
    """

    pane_id: str
    process: PtyProcess = field(default_factory=PtyProcess)
    screen: CogitatorScreen = field(default_factory=lambda: CogitatorScreen(80, 24))
    stream: CogitatorStream = field(init=False)
    _on_boundary_callbacks: list[Callable[[CommandBoundary], None]] = field(
        default_factory=list, repr=False
    )
    _on_output_callbacks: list[Callable[[str], None]] = field(
        default_factory=list, repr=False
    )

    def __post_init__(self) -> None:
        self.stream = CogitatorStream(self.screen)
        self.screen.on_command_boundary = self._dispatch_boundary

    async def start(self, cols: int = 80, rows: int = 24) -> None:
        self.screen = CogitatorScreen(cols, rows)
        self.stream = CogitatorStream(self.screen)
        self.screen.on_command_boundary = self._dispatch_boundary
        await self.process.spawn(cols=cols, rows=rows)

    def feed(self, data: str) -> None:
        """Feed raw PTY output into the stream. Called from TerminalPane read loop."""
        self.stream.feed(data)
        for cb in self._on_output_callbacks:
            try:
                cb(data)
            except Exception:
                pass

    async def write(self, data: str) -> None:
        await self.process.write(data)

    async def resize(self, cols: int, rows: int) -> None:
        self.screen.resize(rows, cols)
        await self.process.resize(cols, rows)

    def on_command_boundary(self, cb: Callable[[CommandBoundary], None]) -> None:
        self._on_boundary_callbacks.append(cb)

    def on_output(self, cb: Callable[[str], None]) -> None:
        self._on_output_callbacks.append(cb)

    def _dispatch_boundary(self, boundary: CommandBoundary) -> None:
        for cb in self._on_boundary_callbacks:
            try:
                cb(boundary)
            except Exception:
                pass

    async def terminate(self) -> None:
        await self.process.terminate()

    @property
    def is_alive(self) -> bool:
        return self.process.is_alive
