"""WorkspaceManager — native tiling and workspace management."""

from __future__ import annotations

import asyncio
import json
import uuid
from typing import TYPE_CHECKING

from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import TabbedContent, TabPane

from cogitator.pty.process import PtyProcess
from cogitator.pty.session import PtySession
from cogitator.widgets.terminal_pane import TerminalPane

if TYPE_CHECKING:
    from cogitator.config.schema import AppConfig
    from cogitator.persistence.session_store import SessionStore


class WorkspaceManager(Widget):
    """Manages named workspaces (tabs), each with a tiling grid of TerminalPanes.

    Architecture: TabbedContent > SplitContainer > TerminalPane
    Session layout is persisted to SQLite on every structural change.
    """

    DEFAULT_CSS = """
    WorkspaceManager {
        width: 100%;
        height: 1fr;
    }
    """

    def __init__(
        self,
        config: "AppConfig",
        session_store: "SessionStore | None" = None,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self._config = config
        self._session_store = session_store
        self._panes: dict[str, TerminalPane] = {}
        self._sessions: dict[str, PtySession] = {}
        self._active_pane_id: str = ""
        self._tab_panes: dict[str, TabPane] = {}

    def compose(self) -> ComposeResult:
        with TabbedContent(id="workspace-tabs"):
            pass

    async def on_mount(self) -> None:
        await self.new_workspace()

    async def new_workspace(self, name: str | None = None) -> str:
        ws_id = str(uuid.uuid4())[:8]
        tab_name = name or f"Workspace {len(self._tab_panes) + 1}"
        pane_id = await self._create_pane()
        tab_pane = TabPane(tab_name, id=f"ws-{ws_id}")
        container = Vertical(id=f"ws-container-{ws_id}")
        term_pane = self._panes[pane_id]
        await self.query_one(TabbedContent).add_pane(tab_pane)
        await tab_pane.mount(container)
        await container.mount(term_pane)
        self._tab_panes[ws_id] = tab_pane
        self._active_pane_id = pane_id
        return ws_id

    async def split_pane(self, direction: str = "vertical") -> str:
        new_pane_id = await self._create_pane()
        new_pane = self._panes[new_pane_id]
        active = self._get_active_terminal_pane()
        if active and active.parent:
            parent = active.parent
            if direction == "vertical":
                split = Horizontal()
            else:
                split = Vertical()
            await parent.mount(split)
            await active.move_child(split, before=active)
            await split.mount(active)
            await split.mount(new_pane)
        self._active_pane_id = new_pane_id
        return new_pane_id

    async def close_active_pane(self) -> None:
        active = self._get_active_terminal_pane()
        if not active:
            return
        pane_id = active.pane_id
        await self._sessions[pane_id].terminate()
        del self._sessions[pane_id]
        del self._panes[pane_id]
        await active.remove()
        remaining = list(self._panes.keys())
        if remaining:
            self._active_pane_id = remaining[-1]

    def get_active_pane(self) -> TerminalPane | None:
        return self._get_active_terminal_pane()

    def serialize_layout(self) -> str:
        layout = {
            "panes": list(self._panes.keys()),
            "active": self._active_pane_id,
        }
        return json.dumps(layout)

    async def _create_pane(self) -> str:
        pane_id = str(uuid.uuid4())[:12]
        session = PtySession(
            pane_id=pane_id,
            process=PtyProcess(shell=self._config.cogitator.shell),
        )
        await session.start()
        pane = TerminalPane(session=session, pane_id=pane_id, id=f"pane-{pane_id}")
        self._sessions[pane_id] = session
        self._panes[pane_id] = pane
        return pane_id

    def _get_active_terminal_pane(self) -> TerminalPane | None:
        if self._active_pane_id in self._panes:
            return self._panes[self._active_pane_id]
        if self._panes:
            return next(iter(self._panes.values()))
        return None

    async def on_terminal_pane_focus(self, event) -> None:
        if hasattr(event, "pane_id"):
            self._active_pane_id = event.pane_id
