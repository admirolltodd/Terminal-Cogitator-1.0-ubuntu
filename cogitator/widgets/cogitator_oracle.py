"""CogitatorOracle — displays *Cogitator* query responses."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.widget import Widget
from textual.widgets import Static

from cogitator.personality.response_formatter import (
    format_error_explanation,
    format_oracle_response,
)

if TYPE_CHECKING:
    from cogitator.ai.client import ErrorExplanation, GeminiClient
    from cogitator.personality.cogitator import CogitatorPersonality
    from cogitator.pty.screen import CommandBoundary


class CogitatorOracle(Widget):
    """Panel that shows Cogitator oracle responses and error explanations.

    Mounted below the block rail. Toggled visible as needed.
    """

    DEFAULT_CSS = """
    CogitatorOracle {
        width: 100%;
        max-height: 20;
        border: double $primary;
        background: $surface;
        display: none;
    }
    CogitatorOracle.visible {
        display: block;
    }
    """

    def __init__(
        self,
        personality: "CogitatorPersonality",
        gemini_client: "GeminiClient | None" = None,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self._personality = personality
        self._client = gemini_client

    def compose(self) -> ComposeResult:
        with VerticalScroll():
            yield Static("", id="oracle-content")
            yield Static(
                "",
                id="oracle-seal",
                classes="oracle-seal",
            )

    async def show_query_response(self, query: str) -> None:
        if not self._client:
            await self._show_no_ai()
            return
        self.add_class("visible")
        preamble = self._personality.get_oracle_preamble()
        content = self.query_one("#oracle-content", Static)
        content.update(f"[bold yellow]{preamble}[/]")
        response = await self._client.cogitator_query(query)
        addendum = self._personality.get_oracle_addendum()
        rich_text = format_oracle_response(
            query=query,
            raw_response=response.text,
            addendum=addendum,
            processing_ms=response.processing_ms,
        )
        content.update(rich_text)
        self.query_one("#oracle-seal", Static).update("[bold dim]  Press Esc to dismiss[/]")

    async def show_error_explanation(self, boundary: "CommandBoundary") -> None:
        if not self._client:
            await self._show_no_ai()
            return
        self.add_class("visible")
        preamble = self._personality.get_error_explain_preamble()
        content = self.query_one("#oracle-content", Static)
        content.update(f"[bold red]{preamble}[/]")

        from cogitator.ai.error_explainer import explain_boundary
        explanation = await explain_boundary(self._client, boundary)
        rich_text = format_error_explanation(
            command=boundary.command_text,
            exit_code=boundary.exit_code,
            summary=explanation.summary,
            likely_cause=explanation.likely_cause,
            suggested_fix=explanation.suggested_fix,
        )
        content.update(rich_text)

    async def _show_no_ai(self) -> None:
        self.add_class("visible")
        self.query_one("#oracle-content", Static).update(
            "[red]++ERROR++ The Noosphere is unreachable.\n"
            "No Gemini API key configured.\n"
            "Run: cogitator --set-api-key[/]"
        )

    def hide(self) -> None:
        self.remove_class("visible")
