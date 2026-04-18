"""WH40K Cogitator personality state machine."""

from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable

from cogitator.personality import utterances as U


class CogitatorMoodState(Enum):
    NOMINAL = "nominal"
    CONTEMPLATING = "contemplating"
    VEXED = "vexed"
    ECSTATIC = "ecstatic"
    DOCTRINAL_CRISIS = "doctrinal_crisis"
    AWAKENING = "awakening"
    DORMANT = "dormant"


@dataclass
class CogitatorPersonality:
    """Stateful WH40K personality engine. Tracks mood, error counts, uptime."""

    mood: CogitatorMoodState = CogitatorMoodState.AWAKENING
    error_streak: int = 0
    commands_processed: int = 0
    session_start: float = field(default_factory=time.time)
    no_personality: bool = False

    # Callbacks registered by the app to push utterances into the UI
    _utterance_callbacks: list[Callable[[str, str], None]] = field(
        default_factory=list, repr=False
    )

    def get_startup_liturgy(self) -> list[str]:
        if self.no_personality:
            return [f"Terminal Cogitator v1.0.0"]
        return U.BOOT_SEQUENCE[:]

    def get_prompt_decoration(self) -> str:
        if self.no_personality:
            return ""
        return random.choice(U.PROMPT_DECORATIONS)

    def get_error_utterance(self, exit_code: int, command: str) -> str:
        template = random.choice(U.ERROR_UTTERANCES)
        return template.format(exit_code=exit_code, command=command)

    def get_success_utterance(self, command: str, duration_ms: int) -> str | None:
        if self.no_personality:
            return None
        if random.random() > 0.20:
            return None
        return random.choice(U.SUCCESS_UTTERANCES)

    def get_contemplation_utterance(self) -> str:
        return random.choice(U.CONTEMPLATION_UTTERANCES)

    def get_idle_utterance(self, idle_minutes: int) -> str:
        template = random.choice(U.IDLE_UTTERANCES)
        return template.format(minutes=idle_minutes)

    def get_nl_preamble(self) -> str:
        return random.choice(U.NL_COMMAND_PREAMBLE)

    def get_nl_accept(self) -> str:
        return random.choice(U.NL_COMMAND_ACCEPT)

    def get_oracle_preamble(self) -> str:
        return random.choice(U.ORACLE_RESPONSE_PREAMBLE)

    def get_oracle_addendum(self) -> str:
        return random.choice(U.ORACLE_RESPONSE_ADDENDA)

    def get_error_explain_preamble(self) -> str:
        return random.choice(U.ERROR_EXPLAIN_PREAMBLE)

    def get_split_message(self) -> str:
        return random.choice(U.SPLIT_PANE_MESSAGES)

    def get_session_restore_message(self) -> str:
        return random.choice(U.SESSION_RESTORE_MESSAGES)

    def update_mood(self, event: str, **kwargs) -> None:
        """State machine: transitions mood based on events."""
        if event == "command_start":
            self.mood = CogitatorMoodState.CONTEMPLATING
        elif event == "command_success":
            self.error_streak = 0
            self.commands_processed += 1
            self.mood = CogitatorMoodState.NOMINAL
        elif event == "command_error":
            self.error_streak += 1
            self.commands_processed += 1
            if self.error_streak >= 3:
                self.mood = CogitatorMoodState.VEXED
            else:
                self.mood = CogitatorMoodState.DOCTRINAL_CRISIS
        elif event == "idle":
            self.mood = CogitatorMoodState.DORMANT
        elif event == "wakeup":
            self.mood = CogitatorMoodState.NOMINAL

    def register_utterance_callback(self, cb: Callable[[str, str], None]) -> None:
        """Register a callback(text, level) called when personality emits an utterance.
        level is one of: 'info', 'error', 'success'
        """
        self._utterance_callbacks.append(cb)

    def emit(self, text: str, level: str = "info") -> None:
        for cb in self._utterance_callbacks:
            try:
                cb(text, level)
            except Exception:
                pass

    def format_as_cogitator_speech(self, text: str) -> str:
        """Apply Mechanicus language patterns to a string."""
        replacements = {
            "I think": "My logic engines postulate",
            "I believe": "My memory coils suggest",
            "error": "machine-spirit disturbance",
            "Error": "Machine-spirit Disturbance",
            "you": "thee",
            "You": "Thee",
            "your": "thine",
            "Your": "Thine",
        }
        for old, new in replacements.items():
            text = text.replace(old, new)
        return text

    @property
    def uptime_hours(self) -> float:
        return (time.time() - self.session_start) / 3600
