"""Wraps AI responses in WH40K Mechanicus XML liturgy markup."""

from __future__ import annotations

import time

from rich.text import Text
from rich.style import Style


def format_oracle_response(
    query: str,
    raw_response: str,
    addendum: str,
    processing_ms: int,
) -> Text:
    """Render the Mechanicus XML oracle response format with Rich markup."""
    t = Text()

    gold = Style(color="#c8a800", bold=True)
    teal = Style(color="#00b4b4", italic=True)
    parch = Style(color="#c8c8a0")
    dim = Style(color="#6b6b50", italic=True)

    def tag(name: str, content: str, style: Style = parch) -> None:
        t.append(f"  <{name}>", style=gold)
        t.append(content, style=style)
        t.append(f"</{name}>\n", style=gold)

    t.append("<BINARIUS>\n", style=gold)
    tag("COGNITION_LEVEL", "TERTIARY")
    tag("QUERY_RECEIVED", query, style=teal)
    tag("PROCESSING_TIME", f"{processing_ms}ms (3 memory-coils consulted)", style=dim)
    t.append("  <RESPONSE>\n", style=gold)
    for line in raw_response.strip().splitlines():
        t.append(f"    {line}\n", style=parch)
    t.append("  </RESPONSE>\n", style=gold)
    tag("ADDENDUM", addendum, style=dim)
    t.append("  <SEAL>", style=gold)
    t.append("++OMNISSIAH PROTECTS++", style=Style(color="#c8a800", bold=True))
    t.append("</SEAL>\n", style=gold)
    t.append("</BINARIUS>", style=gold)

    return t


def format_error_explanation(
    command: str,
    exit_code: int,
    summary: str,
    likely_cause: str,
    suggested_fix: str,
) -> Text:
    """Render the error explanation in Mechanicus diagnostic format."""
    t = Text()
    gold = Style(color="#c8a800", bold=True)
    red = Style(color="#cc2200", bold=True)
    parch = Style(color="#c8c8a0")
    teal = Style(color="#00b4b4")

    t.append("<ERROR_CODEX_ENTRY>\n", style=red)
    t.append("  <COMMAND>", style=gold)
    t.append(command, style=teal)
    t.append("</COMMAND>\n", style=gold)
    t.append("  <EXIT_CODE>", style=gold)
    t.append(str(exit_code), style=red)
    t.append("</EXIT_CODE>\n", style=gold)
    t.append("  <SUMMARY>", style=gold)
    t.append(summary, style=parch)
    t.append("</SUMMARY>\n", style=gold)
    t.append("  <CAUSE>", style=gold)
    t.append(likely_cause, style=parch)
    t.append("</CAUSE>\n", style=gold)
    t.append("  <SANCTIONED_REMEDY>", style=gold)
    t.append(suggested_fix, style=Style(color="#4a9c4a"))
    t.append("</SANCTIONED_REMEDY>\n", style=gold)
    t.append("</ERROR_CODEX_ENTRY>", style=red)

    return t


def format_nl_result(command: str, explanation: str, flavor: str) -> Text:
    """Render the NL → command translation result."""
    t = Text()
    gold = Style(color="#c8a800", bold=True)
    green = Style(color="#4a9c4a", bold=True)
    dim = Style(color="#6b6b50", italic=True)
    teal = Style(color="#00b4b4", italic=True)

    t.append("++COMMAND TRANSLATION COMPLETE++\n\n", style=gold)
    t.append(f"  {command}\n\n", style=green)
    if explanation:
        t.append(f"  {explanation}\n\n", style=dim)
    t.append(f"  {flavor}\n", style=teal)
    t.append("\n  [Enter: Execute]  [e: Edit in buffer]  [Esc: Abandon heresy]", style=dim)

    return t
