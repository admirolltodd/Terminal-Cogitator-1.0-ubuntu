"""Post-process command output to detect and linkify semantic tokens."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Callable

from rich.style import Style
from rich.text import Text

# Regex patterns for semantic tokens
_FILE_PATH_RE = re.compile(
    r"(?<!\w)(/(?:[^\s:'\"\x00-\x1f]+))"
)
_RELATIVE_PATH_RE = re.compile(
    r"(?<!\w)(\.{1,2}/[^\s:'\"\x00-\x1f]+)"
)
_GIT_SHA_RE = re.compile(r"\b([0-9a-f]{7,40})\b")
_URL_RE = re.compile(r"https?://[^\s<>\"']+")
_ERROR_LINE_RE = re.compile(
    r"(?i)(error|fatal|exception|traceback|warning|failed|denied).*",
)
_COMMAND_RE = re.compile(r"(?m)^(?:\$\s+|#\s+|>\s+)(.+)$")


@dataclass
class SemanticToken:
    kind: str  # "filepath", "git_sha", "url", "error"
    value: str
    start: int
    end: int


class SemanticHighlighter:
    """Scans plain text for semantic tokens and returns a Rich Text with links."""

    def __init__(self, click_handler: Callable[[str, str], None] | None = None) -> None:
        self._click_handler = click_handler

    def highlight(self, text: str) -> Text:
        """Return a Rich Text with semantic tokens styled and made clickable."""
        result = Text(no_wrap=False, overflow="fold")
        pos = 0

        tokens = sorted(self._find_tokens(text), key=lambda t: t.start)

        for token in tokens:
            if token.start > pos:
                result.append(text[pos:token.start])
            result.append(token.value, style=self._style_for(token))
            pos = token.end

        if pos < len(text):
            result.append(text[pos:])

        return result

    def _find_tokens(self, text: str) -> list[SemanticToken]:
        tokens: list[SemanticToken] = []
        seen: set[tuple[int, int]] = set()

        def add(kind: str, m: re.Match) -> None:
            span = (m.start(), m.end())
            if span not in seen:
                seen.add(span)
                tokens.append(SemanticToken(kind, m.group(0), m.start(), m.end()))

        for m in _URL_RE.finditer(text):
            add("url", m)
        for m in _FILE_PATH_RE.finditer(text):
            if os.path.exists(m.group(1)):
                add("filepath", m)
        for m in _RELATIVE_PATH_RE.finditer(text):
            if os.path.exists(m.group(1)):
                add("filepath", m)
        for m in _GIT_SHA_RE.finditer(text):
            add("git_sha", m)

        return tokens

    def _style_for(self, token: SemanticToken) -> Style:
        if token.kind == "filepath":
            return Style(color="#00b4b4", underline=True, link=f"path:{token.value}")
        if token.kind == "git_sha":
            return Style(color="#c8a800", underline=True, link=f"git:{token.value}")
        if token.kind == "url":
            return Style(color="#729fcf", underline=True, link=token.value)
        return Style()
