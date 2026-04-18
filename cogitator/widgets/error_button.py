"""ErrorExplainButton — floats when a command fails, triggers AI explanation."""

from __future__ import annotations

from textual.message import Message
from textual.widget import Widget
from textual.widgets import Button

from cogitator.pty.screen import CommandBoundary


class ErrorExplainButton(Button):
    """A docked button that appears after a failed command.
    Pressing it fires ExplainRequested so the app can call Gemini.
    """

    DEFAULT_CSS = """
    ErrorExplainButton {
        dock: bottom;
        width: auto;
        height: 1;
        background: $secondary;
        color: $foreground;
        border: none;
        text-style: bold;
    }
    ErrorExplainButton:hover {
        background: $error;
    }
    """

    class ExplainRequested(Message):
        def __init__(self, boundary: CommandBoundary) -> None:
            super().__init__()
            self.boundary = boundary

    def __init__(self, boundary: CommandBoundary, **kwargs) -> None:
        super().__init__(
            f"⚠ Explain Error (exit:{boundary.exit_code})",
            **kwargs,
        )
        self._boundary = boundary

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        self.post_message(self.ExplainRequested(self._boundary))
        await self.remove()
