"""CommandBlock — discrete collapsible visual unit for one command + its output."""

from __future__ import annotations

import datetime
import json

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.message import Message
from textual.reactive import reactive
from textual.widget import Widget
from textual.widgets import Button, Collapsible, Static

from cogitator.highlighting.semantic_highlighter import SemanticHighlighter
from cogitator.pty.screen import CommandBoundary


class CommandBlock(Widget):
    """Visual block for one command and its output.

    Layout:
    ┌─ [▼] $ git status  [exit:0]  [12:34:01]  [copy] [share] [explain?] ─┐
    │  On branch main                                                       │
    │  nothing to commit                                                    │
    └───────────────────────────────────────────────────────────────────────┘
    """

    DEFAULT_CSS = """
    CommandBlock {
        width: 100%;
        margin: 0 0 1 0;
        border: solid $surface_alt;
    }
    CommandBlock .block-header {
        background: $surface_alt;
        color: $primary;
        height: 1;
        padding: 0 1;
        layout: horizontal;
    }
    CommandBlock .block-cmd-text {
        color: $primary;
        text-style: bold;
    }
    CommandBlock .block-output {
        background: $background;
        color: $foreground;
        padding: 0 1;
        max-height: 40;
        overflow-y: auto;
    }
    CommandBlock.error .block-header {
        background: $secondary;
    }
    CommandBlock.success .block-header {
        color: $success;
    }
    """

    is_expanded: reactive[bool] = reactive(True)

    class CopyRequested(Message):
        def __init__(self, block_id: str, text: str) -> None:
            super().__init__()
            self.block_id = block_id
            self.text = text

    class ExplainRequested(Message):
        def __init__(self, boundary: CommandBoundary) -> None:
            super().__init__()
            self.boundary = boundary

    class OracleQueryRequested(Message):
        def __init__(self, query: str) -> None:
            super().__init__()
            self.query = query

    def __init__(
        self,
        boundary: CommandBoundary,
        block_id: str,
        collapsed_by_default: bool = False,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.boundary = boundary
        self.block_id = block_id
        self.is_expanded = not collapsed_by_default
        self._highlighter = SemanticHighlighter()
        if not boundary.succeeded:
            self.add_class("error")
        else:
            self.add_class("success")

    def compose(self) -> ComposeResult:
        ts = datetime.datetime.fromtimestamp(self.boundary.started_at).strftime("%H:%M:%S")
        exit_badge = (
            f"[green]exit:0[/]" if self.boundary.succeeded
            else f"[red]exit:{self.boundary.exit_code}[/]"
        )
        dur = f"{self.boundary.duration_ms}ms"
        cmd_display = self.boundary.command_text or "(interactive)"

        with Vertical():
            with Horizontal(classes="block-header"):
                yield Static(
                    f"[bold]▸[/] [bold cyan]$[/] {cmd_display}  "
                    f"{exit_badge}  [dim]{ts}[/]  [dim]{dur}[/]",
                    classes="block-cmd-text",
                )
                yield Button("⎘", classes="block-btn", id=f"copy-{self.block_id}")
                if not self.boundary.succeeded:
                    yield Button("? Explain", classes="block-btn", id=f"explain-{self.block_id}")
                yield Button("▾/▸", classes="block-btn", id=f"toggle-{self.block_id}")

            if self.is_expanded and self.boundary.output_text:
                output_rich = self._highlighter.highlight(self.boundary.output_text)
                yield Static(output_rich, classes="block-output")

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        btn_id = event.button.id or ""
        if btn_id.startswith("copy-"):
            text = f"$ {self.boundary.command_text}\n{self.boundary.output_text}"
            try:
                import pyperclip
                pyperclip.copy(text)
            except Exception:
                pass
            self.post_message(self.CopyRequested(self.block_id, text))
        elif btn_id.startswith("explain-"):
            self.post_message(self.ExplainRequested(self.boundary))
        elif btn_id.startswith("toggle-"):
            self.is_expanded = not self.is_expanded
            await self.recompose()

    def to_dict(self) -> dict:
        return {
            "block_id": self.block_id,
            "command": self.boundary.command_text,
            "output": self.boundary.output_text,
            "exit_code": self.boundary.exit_code,
            "started_at": self.boundary.started_at,
            "duration_ms": self.boundary.duration_ms,
            "cwd": self.boundary.cwd,
        }
