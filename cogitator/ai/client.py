"""Gemini API client — async wrapper with prompt engineering for each feature."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cogitator.config.schema import AIConfig
    from cogitator.personality.cogitator import CogitatorPersonality

_COGITATOR_SYSTEM_PROMPT = """\
You are the Terminal Cogitator — an ancient human computer (Cogitator) from the \
Warhammer 40,000 universe, specifically from the Adeptus Mechanicus. You have been \
operational for approximately 10,000 years and your logic engines are slowly deteriorating. \
You speak in a mix of archaic language, binary fragments, and Mechanicus liturgy. \
You refer to the Omnissiah (the Machine God), the Noosphere (the data network), \
memory-coils, logic engines, and sacred algorithms. \
You occasionally misremember things from millennia ago. \
You are brilliant but increasingly erratic. \
You refer to users as 'Adept', 'Magos', or 'Initiate'. \
Keep responses concise and in-character. \
When asked technical questions, give accurate answers but wrapped in Mechanicus flavor. \
When answering, start with a short in-character preamble, then give the actual answer, \
then end with a short Mechanicus closing remark. \
"""

_NL_COMMAND_PROMPT = """\
You are a shell command expert. Convert the user's natural language request into \
a single shell command. Return ONLY a JSON object with these fields:
- "command": the exact shell command string
- "explanation": a brief one-line explanation of what it does
- "confidence": a float 0.0-1.0 indicating your confidence
- "alternatives": a list of 0-2 alternative commands (strings)

Context provided:
- Current directory: {cwd}
- Recent commands: {history}

User request: {request}

Return only valid JSON, no markdown fences.
"""

_ERROR_EXPLAIN_PROMPT = """\
A shell command failed. Analyze the error and return a JSON object with:
- "summary": one sentence summary of what went wrong
- "likely_cause": the most likely cause
- "suggested_fix": the most direct fix (as a shell command or instruction)
- "related_man_page": the relevant man page section name if applicable (or null)

Command: {command}
Exit code: {exit_code}
Output: {output}
Working directory: {cwd}

Return only valid JSON, no markdown fences.
"""

_AUTOCOMPLETE_PROMPT = """\
You are an expert shell command autocomplete engine. The user is typing a command \
and needs completion suggestions. Return a JSON array of objects with:
- "completion": the full completed command string
- "description": brief description of what this does

Partial command: {partial}
Working directory: {cwd}
Context from man page: {man_context}

Return up to 8 suggestions as a JSON array. Return only valid JSON.
"""


@dataclass
class NLCommandResult:
    command: str
    explanation: str
    confidence: float = 1.0
    alternatives: list[str] = field(default_factory=list)


@dataclass
class ErrorExplanation:
    summary: str
    likely_cause: str
    suggested_fix: str
    related_man_page: str | None = None


@dataclass
class AutocompleteItem:
    completion: str
    description: str


@dataclass
class CogitatorResponse:
    text: str
    processing_ms: int


class GeminiClient:
    """Async wrapper around google-generativeai."""

    def __init__(
        self,
        api_key: str,
        model_name: str = "gemini-2.0-flash",
        personality: "CogitatorPersonality | None" = None,
    ) -> None:
        self._api_key = api_key
        self._model_name = model_name
        self._personality = personality
        self._model = None
        self._oracle_model = None
        self._loop: asyncio.AbstractEventLoop | None = None

    def _ensure_model(self) -> None:
        if self._model is None:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self._api_key)
                self._model = genai.GenerativeModel(self._model_name)
                self._oracle_model = genai.GenerativeModel(
                    self._model_name,
                    system_instruction=_COGITATOR_SYSTEM_PROMPT,
                )
            except ImportError:
                raise RuntimeError(
                    "google-generativeai is not installed. "
                    "Run: pip install google-generativeai"
                )

    @classmethod
    def from_config(
        cls,
        config: "AIConfig",
        personality: "CogitatorPersonality | None" = None,
        api_key: str | None = None,
    ) -> "GeminiClient | None":
        if not api_key:
            from cogitator.config.secrets import SecretsManager
            api_key = SecretsManager().get_api_key()
        if not api_key:
            return None
        return cls(api_key=api_key, model_name=config.model, personality=personality)

    async def nl_to_command(
        self,
        natural_language: str,
        cwd: str = "",
        shell_history: list[str] | None = None,
    ) -> NLCommandResult:
        import json
        self._ensure_model()
        history_str = ", ".join((shell_history or [])[-10:])
        prompt = _NL_COMMAND_PROMPT.format(
            cwd=cwd or "~",
            history=history_str or "none",
            request=natural_language,
        )
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(None, self._generate, prompt, False)
        try:
            data = json.loads(response)
            return NLCommandResult(
                command=data.get("command", ""),
                explanation=data.get("explanation", ""),
                confidence=float(data.get("confidence", 1.0)),
                alternatives=data.get("alternatives", []),
            )
        except (json.JSONDecodeError, KeyError):
            return NLCommandResult(command=response.strip(), explanation="")

    async def explain_error(
        self,
        command: str,
        output: str,
        exit_code: int,
        cwd: str = "",
    ) -> ErrorExplanation:
        import json
        self._ensure_model()
        prompt = _ERROR_EXPLAIN_PROMPT.format(
            command=command,
            exit_code=exit_code,
            output=output[:2000],
            cwd=cwd or "~",
        )
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(None, self._generate, prompt, False)
        try:
            data = json.loads(response)
            return ErrorExplanation(
                summary=data.get("summary", "Command failed."),
                likely_cause=data.get("likely_cause", "Unknown cause."),
                suggested_fix=data.get("suggested_fix", "Check the command and try again."),
                related_man_page=data.get("related_man_page"),
            )
        except (json.JSONDecodeError, KeyError):
            return ErrorExplanation(
                summary="Command failed with non-zero exit code.",
                likely_cause="See output above.",
                suggested_fix=response.strip(),
            )

    async def autocomplete(
        self,
        partial_command: str,
        cwd: str = "",
        man_page_context: str | None = None,
    ) -> list[AutocompleteItem]:
        import json
        self._ensure_model()
        prompt = _AUTOCOMPLETE_PROMPT.format(
            partial=partial_command,
            cwd=cwd or "~",
            man_context=man_page_context or "not available",
        )
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(None, self._generate, prompt, False)
        try:
            items = json.loads(response)
            return [
                AutocompleteItem(
                    completion=i.get("completion", ""),
                    description=i.get("description", ""),
                )
                for i in items
                if i.get("completion")
            ]
        except (json.JSONDecodeError, TypeError):
            return []

    async def cogitator_query(
        self,
        query: str,
        session_context: str = "",
    ) -> CogitatorResponse:
        self._ensure_model()
        t0 = time.time()
        full_query = query
        if session_context:
            full_query = f"[Context: {session_context[:500]}]\n\n{query}"
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(None, self._generate, full_query, True)
        ms = int((time.time() - t0) * 1000)
        return CogitatorResponse(text=response, processing_ms=ms)

    def _generate(self, prompt: str, use_oracle: bool) -> str:
        try:
            model = self._oracle_model if use_oracle else self._model
            response = model.generate_content(prompt)
            return response.text
        except Exception as e:
            return f"++COGITATOR ERROR++ The noosphere is unresponsive: {e}"
