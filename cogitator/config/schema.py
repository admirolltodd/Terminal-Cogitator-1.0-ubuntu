"""Typed configuration dataclasses for Terminal Cogitator."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class CogitatorConfig:
    shell: str = "/bin/bash"
    startup_liturgy: bool = True
    idle_utterances: bool = True
    idle_timeout_seconds: int = 300
    scrollback_lines: int = 10000


@dataclass
class AIConfig:
    provider: str = "gemini"
    model: str = "gemini-2.0-flash"
    nl_command_enabled: bool = True
    error_explain_enabled: bool = True
    autocomplete_enabled: bool = True
    autocomplete_debounce_ms: int = 400
    max_tokens: int = 2048


@dataclass
class WorkspaceConfig:
    restore_on_startup: bool = True
    default_layout: str = "single"
    tab_title_format: str = "{index}: {cwd_basename}"


@dataclass
class AppearanceConfig:
    theme: str = "cogitator"
    font_size: int = 14
    command_block_collapsed_by_default: bool = False
    show_exit_code_badge: bool = True
    show_duration_badge: bool = True
    timestamp_format: str = "%H:%M:%S"


@dataclass
class KeybindingsConfig:
    nl_command: str = "ctrl+g"
    time_travel: str = "ctrl+shift+h"
    split_vertical: str = "ctrl+backslash"
    split_horizontal: str = "ctrl+minus"
    new_tab: str = "ctrl+t"
    close_pane: str = "ctrl+w"
    cogitator_help: str = "f1"


@dataclass
class PluginsConfig:
    enabled: list[str] = field(default_factory=list)
    config: dict[str, dict] = field(default_factory=dict)


@dataclass
class AppConfig:
    cogitator: CogitatorConfig = field(default_factory=CogitatorConfig)
    ai: AIConfig = field(default_factory=AIConfig)
    workspace: WorkspaceConfig = field(default_factory=WorkspaceConfig)
    appearance: AppearanceConfig = field(default_factory=AppearanceConfig)
    keybindings: KeybindingsConfig = field(default_factory=KeybindingsConfig)
    plugins: PluginsConfig = field(default_factory=PluginsConfig)

    @property
    def config_dir(self) -> Path:
        return Path.home() / ".cogitator"

    @property
    def db_path(self) -> Path:
        return self.config_dir / "sessions.db"

    @property
    def themes_dir(self) -> Path:
        return self.config_dir / "themes"

    @property
    def plugins_dir(self) -> Path:
        return self.config_dir / "plugins"
