"""Tests for the WH40K personality system."""

import pytest
from cogitator.personality.cogitator import CogitatorMoodState, CogitatorPersonality
from cogitator.personality.response_formatter import format_oracle_response


def test_startup_liturgy_returns_lines():
    p = CogitatorPersonality()
    lines = p.get_startup_liturgy()
    assert len(lines) > 0
    assert any("OMNISSIAH" in l or "COGITATOR" in l for l in lines)


def test_no_personality_returns_minimal_boot():
    p = CogitatorPersonality(no_personality=True)
    lines = p.get_startup_liturgy()
    assert len(lines) == 1


def test_error_utterance_formats_exit_code():
    p = CogitatorPersonality()
    utterance = p.get_error_utterance(127, "badcommand")
    assert "127" in utterance


def test_mood_transitions_on_error():
    p = CogitatorPersonality()
    p.update_mood("command_error")
    assert p.mood in (CogitatorMoodState.DOCTRINAL_CRISIS, CogitatorMoodState.VEXED)
    assert p.error_streak == 1


def test_mood_resets_on_success():
    p = CogitatorPersonality()
    p.update_mood("command_error")
    p.update_mood("command_success")
    assert p.error_streak == 0
    assert p.mood == CogitatorMoodState.NOMINAL


def test_vexed_after_three_errors():
    p = CogitatorPersonality()
    for _ in range(3):
        p.update_mood("command_error")
    assert p.mood == CogitatorMoodState.VEXED
    assert p.error_streak == 3


def test_success_utterance_probability():
    p = CogitatorPersonality()
    results = [p.get_success_utterance("ls", 10) for _ in range(100)]
    non_none = [r for r in results if r is not None]
    # Should be ~20% — allow generous range 5-50%
    assert 5 <= len(non_none) <= 50


def test_utterance_callback_fired():
    p = CogitatorPersonality()
    received = []
    p.register_utterance_callback(lambda t, l: received.append((t, l)))
    p.emit("Hello, Adept", "info")
    assert len(received) == 1
    assert received[0] == ("Hello, Adept", "info")


def test_format_oracle_response_returns_rich_text():
    from rich.text import Text
    result = format_oracle_response(
        query="What is the Omnissiah?",
        raw_response="The Machine God of the Adeptus Mechanicus.",
        addendum="Logic Engine IV contributed.",
        processing_ms=42,
    )
    assert isinstance(result, Text)
    plain = result.plain
    assert "BINARIUS" in plain
    assert "Omnissiah" in plain


def test_format_as_cogitator_speech():
    p = CogitatorPersonality()
    result = p.format_as_cogitator_speech("I think you have an error here.")
    assert "logic engines postulate" in result
    assert "machine-spirit disturbance" in result
