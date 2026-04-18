"""NLOverlay — Ctrl+G modal for Natural Language → Shell Command translation."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.message import Message
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, LoadingIndicator, Static

if TYPE_CHECKING:
    from cogitator.ai.client import GeminiClient
    from cogitator.personality.cogitator import CogitatorPersonality


class NLOverlay(ModalScreen):
    """Modal overlay: user types English, gets a shell command back.

    Flow:
    1. User presses Ctrl+G
    2. Types natural language query
    3. Gemini translates → command shown with explanation + personality quip
    4. Enter → inject command into active pane; Esc → cancel
    """

    BINDINGS = [
        Binding("escape", "dismiss", "Cancel"),
    ]

    DEFAULT_CSS = """
    NLOverlay {
        align: center middle;
    }
    NLOverlay > Vertical {
        width: 70%;
        max-height: 22;
        border: double $primary;
        background: $surface;
        padding: 1 2;
    }
    """

    class CommandAccepted(Message):
        def __init__(self, command: str) -> None:
            super().__init__()
            self.command = command

    def __init__(
        self,
        gemini_client: "GeminiClient | None",
        personality: "CogitatorPersonality",
        cwd: str = "",
        history: list[str] | None = None,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self._client = gemini_client
        self._personality = personality
        self._cwd = cwd
        self._history = history or []
        self._pending_command: str = ""

    def compose(self) -> ComposeResult:
        with Vertical():
            yield Label(
                "++COMMAND TRANSLATION CONSOLE++\n"
                "Describe thine desired operation, Adept:",
                id="nl-title",
            )
            yield Input(placeholder="e.g. find all python files modified yesterday", id="nl-input")
            yield Static("", id="nl-loading")
            yield Static("", id="nl-result")
            yield Static("", id="nl-flavor")
            yield Static(
                "[dim]Enter: Execute  |  Esc: Abandon heresy[/]",
                id="nl-hint",
            )

    def on_mount(self) -> None:
        self.query_one("#nl-input", Input).focus()

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        nl_text = event.value.strip()
        if not nl_text:
            return
        if not self._client:
            self.query_one("#nl-result", Static).update(
                "[red]++ERROR++ No Gemini API key configured. "
                "Run: cogitator --set-api-key[/]"
            )
            return
        loading = self.query_one("#nl-loading", Static)
        loading.update(
            f"[bold yellow]{self._personality.get_nl_preamble()}[/]"
        )
        asyncio.create_task(self._query(nl_text))

    async def _query(self, nl_text: str) -> None:
        from cogitator.ai.nl_to_command import translate
        result = await translate(self._client, nl_text, self._cwd, self._history)
        self._pending_command = result.command

        self.query_one("#nl-loading", Static).update("")
        self.query_one("#nl-result", Static).update(
            f"[bold green]  {result.command}[/]\n\n"
            f"[dim]  {result.explanation}[/]" if result.explanation else
            f"[bold green]  {result.command}[/]"
        )
        self.query_one("#nl-flavor", Static).update(
            f"[italic cyan]  {self._personality.get_nl_accept()}[/]"
        )
        self.query_one("#nl-hint", Static).update(
            "[dim]Enter: Execute  |  Esc: Abandon heresy[/]"
        )
        self.query_one("#nl-input", Input).focus()

    async def on_key(self, event) -> None:
        if event.key == "enter" and self._pending_command:
            self.dismiss(self._pending_command)

    def on_dismiss(self, result=None) -> None:
        pass
