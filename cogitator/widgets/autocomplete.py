"""AutocompleteDropdown — AI-powered IntelliSense for shell commands."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from textual.app import ComposeResult
from textual.message import Message
from textual.widget import Widget
from textual.widgets import ListView, ListItem, Static

if TYPE_CHECKING:
    from cogitator.ai.client import AutocompleteItem, GeminiClient


class AutocompleteDropdown(Widget):
    """Floating dropdown showing command completion suggestions."""

    DEFAULT_CSS = """
    AutocompleteDropdown {
        width: 60;
        max-height: 10;
        background: $surface;
        border: solid $accent;
        layer: overlay;
        display: none;
    }
    AutocompleteDropdown.visible {
        display: block;
    }
    """

    class ItemSelected(Message):
        def __init__(self, completion: str) -> None:
            super().__init__()
            self.completion = completion

    def __init__(self, gemini_client: "GeminiClient | None" = None, **kwargs) -> None:
        super().__init__(**kwargs)
        self._client = gemini_client
        self._items: list["AutocompleteItem"] = []
        self._debounce_task: asyncio.Task | None = None
        self._debounce_ms: int = 400

    def compose(self) -> ComposeResult:
        yield ListView(id="ac-list")

    async def update_for(self, partial: str, cwd: str) -> None:
        if self._debounce_task:
            self._debounce_task.cancel()
        self._debounce_task = asyncio.create_task(
            self._debounced_fetch(partial, cwd)
        )

    async def _debounced_fetch(self, partial: str, cwd: str) -> None:
        await asyncio.sleep(self._debounce_ms / 1000)
        from cogitator.ai.intellisense import get_completions
        items = await get_completions(partial, cwd, self._client)
        await self._render_items(items)

    async def _render_items(self, items: list["AutocompleteItem"]) -> None:
        self._items = items
        lv = self.query_one("#ac-list", ListView)
        await lv.clear()
        if items:
            for item in items[:8]:
                label = f"{item.completion}  [dim]{item.description}[/]"
                await lv.append(ListItem(Static(label)))
            self.add_class("visible")
        else:
            self.remove_class("visible")

    async def on_list_view_selected(self, event: ListView.Selected) -> None:
        idx = event.list_view.index
        if idx is not None and 0 <= idx < len(self._items):
            self.post_message(self.ItemSelected(self._items[idx].completion))
            self.remove_class("visible")

    def hide(self) -> None:
        self.remove_class("visible")
