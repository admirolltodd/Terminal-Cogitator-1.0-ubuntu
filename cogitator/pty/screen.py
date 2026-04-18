"""CogitatorScreen: pyte VT100 emulator with OSC 133 shell-integration parser."""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Callable

import pyte
from rich.style import Style
from rich.text import Text

# OSC 133 sequence: ESC ] 133 ; <event> [; <param>] BEL
_OSC_RE = re.compile(r"\x1b\]133;([A-D])(?:;(-?\d+))?\x07")

# 16-color pyte name → Rich color string
_PYTE_COLOR_MAP: dict[str, str] = {
    "default":       "",
    "black":         "#2e3436",
    "red":           "#cc0000",
    "green":         "#4e9a06",
    "brown":         "#c4a000",
    "blue":          "#3465a4",
    "magenta":       "#75507b",
    "cyan":          "#06989a",
    "white":         "#d3d7cf",
    "brightblack":   "#555753",
    "brightred":     "#ef2929",
    "brightgreen":   "#8ae234",
    "brightyellow":  "#fce94f",
    "brightblue":    "#729fcf",
    "brightmagenta": "#ad7fa8",
    "brightcyan":    "#34e2e2",
    "brightwhite":   "#eeeeec",
}


def _pyte_color_to_rich(color: str) -> str:
    if not color or color == "default":
        return ""
    if color in _PYTE_COLOR_MAP:
        return _PYTE_COLOR_MAP[color]
    # 256-color index
    if color.isdigit():
        return f"color({color})"
    # Truecolor hex (pyte returns as 6-char hex string without #)
    if len(color) == 6 and all(c in "0123456789abcdefABCDEF" for c in color):
        return f"#{color}"
    return ""


@dataclass
class CommandBoundary:
    """Data captured between OSC 133;C (pre-exec) and OSC 133;D (post-exec)."""

    command_text: str
    output_lines: list[str]
    exit_code: int
    started_at: float
    ended_at: float
    cwd: str = ""

    @property
    def duration_ms(self) -> int:
        return int((self.ended_at - self.started_at) * 1000)

    @property
    def output_text(self) -> str:
        return "\n".join(self.output_lines)

    @property
    def succeeded(self) -> bool:
        return self.exit_code == 0


class CogitatorScreen(pyte.Screen):
    """Extends pyte.Screen with:
    - OSC 133 parser for command boundary detection
    - Alternate screen tracking (for interactive programs)
    - Rich text rendering
    """

    def __init__(self, cols: int = 80, rows: int = 24) -> None:
        super().__init__(cols, rows)
        self.in_alternate_screen: bool = False
        self._command_text: str = ""
        self._command_started_at: float = 0.0
        self._recording_output: bool = False
        self._output_buffer: list[str] = []
        self._cwd: str = ""
        self.on_command_boundary: Callable[[CommandBoundary], None] | None = None

    # ── Alternate screen detection ──────────────────────────────────────────

    def set_mode(self, mode: int, *args, **kwargs) -> None:  # type: ignore[override]
        if mode in (47, 1047, 1049):
            self.in_alternate_screen = True
        super().set_mode(mode, *args, **kwargs)

    def reset_mode(self, mode: int, *args, **kwargs) -> None:  # type: ignore[override]
        if mode in (47, 1047, 1049):
            self.in_alternate_screen = False
        super().reset_mode(mode, *args, **kwargs)

    # ── OSC 133 handling ────────────────────────────────────────────────────

    def handle_osc_133(self, event: str, param: str | None) -> None:
        """Called by CogitatorStream when it intercepts an OSC 133 sequence."""
        if event == "A":
            # PROMPT_START — prompt is being drawn
            pass
        elif event == "B":
            # COMMAND_START — user is typing a command
            self._command_text = ""
        elif event == "C":
            # PRE_EXEC — command has been submitted, about to run
            self._command_started_at = time.time()
            self._recording_output = True
            self._output_buffer.clear()
        elif event == "D":
            # COMMAND_END — command finished; param is exit code
            if self._recording_output:
                self._recording_output = False
                exit_code = int(param) if param is not None else 0
                boundary = CommandBoundary(
                    command_text=self._command_text.strip(),
                    output_lines=self._output_buffer[:],
                    exit_code=exit_code,
                    started_at=self._command_started_at,
                    ended_at=time.time(),
                    cwd=self._cwd,
                )
                self._output_buffer.clear()
                if self.on_command_boundary:
                    self.on_command_boundary(boundary)

    def record_output_line(self, line: str) -> None:
        if self._recording_output:
            self._output_buffer.append(line)

    def set_command_text(self, text: str) -> None:
        self._command_text = text

    def set_cwd(self, cwd: str) -> None:
        self._cwd = cwd

    # ── Rich rendering ──────────────────────────────────────────────────────

    def to_rich_text(self) -> Text:
        """Convert the current pyte screen buffer to a Rich Text renderable."""
        result = Text(no_wrap=True, overflow="fold")
        for y in range(self.lines):
            row = self.buffer[y]
            for x in range(self.columns):
                char = row.get(x, pyte.screens.Char(" "))
                style = self._char_to_style(char)
                glyph = char.data if char.data else " "
                result.append(glyph, style=style)
            if y < self.lines - 1:
                result.append("\n")
        return result

    def _char_to_style(self, char: "pyte.screens.Char") -> Style:
        fg = _pyte_color_to_rich(char.fg) if char.fg else ""
        bg = _pyte_color_to_rich(char.bg) if char.bg else ""
        reverse = getattr(char, "reverse", False)
        if reverse:
            fg, bg = bg, fg
        return Style(
            color=fg or None,
            bgcolor=bg or None,
            bold=getattr(char, "bold", False),
            italic=getattr(char, "italics", False),
            underline=getattr(char, "underscore", False),
            strike=getattr(char, "strikethrough", False),
        )

    @property
    def cursor_pos(self) -> tuple[int, int]:
        return self.cursor.x, self.cursor.y


class CogitatorStream(pyte.Stream):
    """Custom stream that extracts OSC 133 sequences before pyte processes them,
    and feeds clean data to CogitatorScreen. Also captures visible output lines
    for command boundary recording.
    """

    def __init__(self, screen: CogitatorScreen) -> None:
        super().__init__(screen)
        self._cog_screen = screen

    def feed(self, data: str) -> None:
        """Pre-process data: extract OSC 133, then feed remainder to pyte."""
        cleaned = _OSC_RE.sub(self._handle_osc_match, data)
        # Capture visible text lines for output recording
        if self._cog_screen._recording_output:
            for line in cleaned.split("\n"):
                stripped = _strip_ansi(line)
                if stripped.strip():
                    self._cog_screen.record_output_line(stripped)
        super().feed(cleaned)

    def _handle_osc_match(self, m: re.Match) -> str:
        event = m.group(1)
        param = m.group(2)
        self._cog_screen.handle_osc_133(event, param)
        return ""


_ANSI_ESCAPE = re.compile(
    r"\x1b(?:"
    r"\[[0-?]*[ -/]*[@-~]"  # CSI: ESC [ ... final_byte
    r"|\][^\x07]*\x07"       # OSC: ESC ] ... BEL
    r"|[@-Z\\^_]"            # Fe two-char sequences (not [ or ])
    r")"
)


def _strip_ansi(text: str) -> str:
    return _ANSI_ESCAPE.sub("", text)
