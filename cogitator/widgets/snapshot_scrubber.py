"""SnapshotScrubber — time-travel UI for session history."""

from __future__ import annotations

import datetime
from typing import TYPE_CHECKING

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical, VerticalScroll
from textual.message import Message
from textual.screen import ModalScreen
from textual.widgets import Button, Label, ListItem, ListView, Static

if TYPE_CHECKING:
    from cogitator.persistence.models import SnapshotRecord
    from cogitator.persistence.session_store import SessionStore


class SnapshotScrubber(ModalScreen):
    """Modal overlay for time-travel through session history.

    Shows all snapshots for the current session. Selecting one
    emits SnapshotSelected so the app can restore that state.
    """

    BINDINGS = [
        Binding("escape", "dismiss", "Close"),
        Binding("enter", "select", "Restore"),
    ]

    DEFAULT_CSS = """
    SnapshotScrubber {
        align: center middle;
    }
    SnapshotScrubber > Vertical {
        width: 80%;
        height: 60%;
        border: double $accent;
        background: $surface;
        padding: 1;
    }
    .snapshot-title {
        color: $accent;
        text-style: bold;
        margin-bottom: 1;
    }
    """

    class SnapshotSelected(Message):
        def __init__(self, snapshot: "SnapshotRecord") -> None:
            super().__init__()
            self.snapshot = snapshot

    def __init__(
        self,
        snapshots: list["SnapshotRecord"],
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self._snapshots = snapshots

    def compose(self) -> ComposeResult:
        with Vertical():
            yield Label(
                "++TIME-TRAVEL PROTOCOL++\n"
                "Select a memory-coil snapshot to restore, Adept:",
                classes="snapshot-title",
            )
            with VerticalScroll():
                lv = ListView(id="snapshot-list")
                yield lv
            yield Static("[dim]Enter: Restore  |  Esc: Return to present[/]")

    async def on_mount(self) -> None:
        lv = self.query_one("#snapshot-list", ListView)
        for snap in self._snapshots:
            ts = datetime.datetime.fromtimestamp(snap.taken_at).strftime(
                "%Y-%m-%d %H:%M:%S"
            )
            label = f"[cyan]{ts}[/]  blocks:{snap.block_count}"
            if snap.thumbnail_text:
                label += f"  [dim]{snap.thumbnail_text[:40]}[/]"
            await lv.append(ListItem(Static(label)))

    async def on_list_view_selected(self, event: ListView.Selected) -> None:
        idx = event.list_view.index
        if idx is not None and 0 <= idx < len(self._snapshots):
            snap = self._snapshots[idx]
            self.post_message(self.SnapshotSelected(snap))
            self.dismiss()
