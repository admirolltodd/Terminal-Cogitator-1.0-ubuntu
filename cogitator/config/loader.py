"""TOML configuration loader for Terminal Cogitator."""

from __future__ import annotations

import tomllib
from pathlib import Path

from cogitator.config.schema import (
    AIConfig,
    AppConfig,
    AppearanceConfig,
    CogitatorConfig,
    KeybindingsConfig,
    PluginsConfig,
    WorkspaceConfig,
)

CONFIG_DIR = Path.home() / ".cogitator"
CONFIG_PATH = CONFIG_DIR / "config.toml"

DEFAULT_CONFIG_TOML = """\
# Terminal Cogitator Configuration
# Praise the Omnissiah. Initializing data-wafer...

[cogitator]
shell = "/bin/bash"
startup_liturgy = true
idle_utterances = true
idle_timeout_seconds = 300
scrollback_lines = 10000

[ai]
provider = "gemini"
model = "gemini-2.0-flash"
nl_command_enabled = true
error_explain_enabled = true
autocomplete_enabled = true
autocomplete_debounce_ms = 400
max_tokens = 2048

[workspace]
restore_on_startup = true
default_layout = "single"
tab_title_format = "{index}: {cwd_basename}"

[appearance]
theme = "cogitator"
font_size = 14
command_block_collapsed_by_default = false
show_exit_code_badge = true
show_duration_badge = true
timestamp_format = "%H:%M:%S"

[keybindings]
nl_command = "ctrl+g"
time_travel = "ctrl+shift+h"
split_vertical = "ctrl+backslash"
split_horizontal = "ctrl+minus"
new_tab = "ctrl+t"
close_pane = "ctrl+w"
cogitator_help = "f1"

[plugins]
enabled = []
"""


class ConfigError(Exception):
    pass


class ConfigLoader:
    def __init__(self, config_path: Path | None = None) -> None:
        self._path = config_path or CONFIG_PATH

    def load(self) -> AppConfig:
        self._ensure_config_dir()
        if not self._path.exists():
            self._write_default()
        try:
            with open(self._path, "rb") as f:
                raw = tomllib.load(f)
        except tomllib.TOMLDecodeError as e:
            raise ConfigError(f"Failed to parse config at {self._path}: {e}") from e
        return self._build(raw)

    def _build(self, raw: dict) -> AppConfig:
        def _section(key: str) -> dict:
            return raw.get(key, {})

        c = _section("cogitator")
        a = _section("ai")
        w = _section("workspace")
        ap = _section("appearance")
        k = _section("keybindings")
        p = _section("plugins")

        return AppConfig(
            cogitator=CogitatorConfig(
                shell=c.get("shell", "/bin/bash"),
                startup_liturgy=c.get("startup_liturgy", True),
                idle_utterances=c.get("idle_utterances", True),
                idle_timeout_seconds=c.get("idle_timeout_seconds", 300),
                scrollback_lines=c.get("scrollback_lines", 10000),
            ),
            ai=AIConfig(
                provider=a.get("provider", "gemini"),
                model=a.get("model", "gemini-2.0-flash"),
                nl_command_enabled=a.get("nl_command_enabled", True),
                error_explain_enabled=a.get("error_explain_enabled", True),
                autocomplete_enabled=a.get("autocomplete_enabled", True),
                autocomplete_debounce_ms=a.get("autocomplete_debounce_ms", 400),
                max_tokens=a.get("max_tokens", 2048),
            ),
            workspace=WorkspaceConfig(
                restore_on_startup=w.get("restore_on_startup", True),
                default_layout=w.get("default_layout", "single"),
                tab_title_format=w.get("tab_title_format", "{index}: {cwd_basename}"),
            ),
            appearance=AppearanceConfig(
                theme=ap.get("theme", "cogitator"),
                font_size=ap.get("font_size", 14),
                command_block_collapsed_by_default=ap.get(
                    "command_block_collapsed_by_default", False
                ),
                show_exit_code_badge=ap.get("show_exit_code_badge", True),
                show_duration_badge=ap.get("show_duration_badge", True),
                timestamp_format=ap.get("timestamp_format", "%H:%M:%S"),
            ),
            keybindings=KeybindingsConfig(
                nl_command=k.get("nl_command", "ctrl+g"),
                time_travel=k.get("time_travel", "ctrl+shift+h"),
                split_vertical=k.get("split_vertical", "ctrl+backslash"),
                split_horizontal=k.get("split_horizontal", "ctrl+minus"),
                new_tab=k.get("new_tab", "ctrl+t"),
                close_pane=k.get("close_pane", "ctrl+w"),
                cogitator_help=k.get("cogitator_help", "f1"),
            ),
            plugins=PluginsConfig(
                enabled=p.get("enabled", []),
                config=p.get("config", {}),
            ),
        )

    def _ensure_config_dir(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    def _write_default(self) -> None:
        self._path.write_text(DEFAULT_CONFIG_TOML, encoding="utf-8")
