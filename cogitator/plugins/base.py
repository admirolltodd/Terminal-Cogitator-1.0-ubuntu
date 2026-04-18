"""CogitatorPlugin abstract base class — the public plugin API."""

from __future__ import annotations

from abc import ABC
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from cogitator.pty.screen import CommandBoundary


@dataclass
class PluginMetadata:
    name: str
    version: str = "1.0.0"
    author: str = "Unknown Adept"
    description: str = ""
    requires_ai: bool = False


class AppContext:
    """Minimal context object passed to plugins on load."""

    def __init__(self) -> None:
        self.session_id: str = ""
        self.config: Any = None
        self.gemini_client: Any = None
        self._emit_utterance: Any = None

    def emit_utterance(self, text: str, level: str = "info") -> None:
        if self._emit_utterance:
            self._emit_utterance(text, level)


class CogitatorPlugin(ABC):
    """Base class for all Terminal Cogitator plugins.

    Third-party plugins are discovered via importlib.metadata entry_points
    in the 'cogitator.plugins' group:

        [project.entry-points."cogitator.plugins"]
        my-plugin = "my_package.plugin_module:MyPluginClass"

    Only plugins listed in config.toml [plugins] enabled are instantiated.
    """

    metadata: PluginMetadata = PluginMetadata(name="unnamed-plugin")
    _app_context: AppContext | None = None

    def on_load(self, app_context: AppContext) -> None:
        self._app_context = app_context

    def on_unload(self) -> None:
        pass

    async def on_command(self, command: str, pane_id: str, cwd: str = "") -> None:
        pass

    async def on_output(self, chunk: str, pane_id: str) -> None:
        pass

    async def on_command_completed(self, boundary: "CommandBoundary") -> None:
        pass

    async def on_error(self, boundary: "CommandBoundary") -> None:
        pass

    async def on_session_restore(self, session_id: str) -> None:
        pass

    def get_keybindings(self) -> list[tuple[str, str, Any]]:
        return []

    def get_config_schema(self) -> dict:
        return {}
