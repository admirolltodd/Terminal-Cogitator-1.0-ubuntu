"""Typed async event dispatcher for plugin hooks."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import TYPE_CHECKING

from cogitator.plugins.base import CogitatorPlugin

if TYPE_CHECKING:
    from cogitator.pty.screen import CommandBoundary


@dataclass
class HookBus:
    """Dispatches plugin hooks concurrently via asyncio.gather."""

    _plugins: list[CogitatorPlugin] = None  # type: ignore

    def __post_init__(self) -> None:
        if self._plugins is None:
            self._plugins = []

    def register(self, plugin: CogitatorPlugin) -> None:
        self._plugins.append(plugin)

    def unregister(self, plugin: CogitatorPlugin) -> None:
        try:
            self._plugins.remove(plugin)
        except ValueError:
            pass

    async def fire_command(self, command: str, pane_id: str, cwd: str = "") -> None:
        await asyncio.gather(
            *[p.on_command(command, pane_id, cwd) for p in self._plugins],
            return_exceptions=True,
        )

    async def fire_output(self, chunk: str, pane_id: str) -> None:
        await asyncio.gather(
            *[p.on_output(chunk, pane_id) for p in self._plugins],
            return_exceptions=True,
        )

    async def fire_completed(self, boundary: "CommandBoundary") -> None:
        await asyncio.gather(
            *[p.on_command_completed(boundary) for p in self._plugins],
            return_exceptions=True,
        )

    async def fire_error(self, boundary: "CommandBoundary") -> None:
        await asyncio.gather(
            *[p.on_error(boundary) for p in self._plugins],
            return_exceptions=True,
        )

    async def fire_session_restore(self, session_id: str) -> None:
        await asyncio.gather(
            *[p.on_session_restore(session_id) for p in self._plugins],
            return_exceptions=True,
        )
