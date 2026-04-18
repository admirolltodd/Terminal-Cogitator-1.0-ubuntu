"""Theme engine — loads TOML theme files and applies CSS variables."""

from __future__ import annotations

import tomllib
from importlib import resources
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cogitator.config.schema import AppConfig

_BUILTIN_THEMES_DIR = Path(__file__).parent / "builtin"


class ThemeEngine:
    def __init__(self, config: "AppConfig") -> None:
        self._config = config
        self._current_theme: dict = {}

    def load(self, theme_name: str | None = None) -> dict:
        name = theme_name or self._config.appearance.theme
        theme_data = self._load_theme_file(name)
        self._current_theme = theme_data
        return theme_data

    def get_css_variables(self) -> str:
        """Return a CSS string of variable overrides from the current theme."""
        colors = self._current_theme.get("colors", {})
        lines = []
        mapping = {
            "background": "$background",
            "surface": "$surface",
            "surface_alt": "$surface_alt",
            "primary": "$primary",
            "secondary": "$secondary",
            "accent": "$accent",
            "foreground": "$foreground",
            "foreground_muted": "$foreground_muted",
            "success": "$success",
            "warning": "$warning",
            "error": "$error",
        }
        for key, var in mapping.items():
            if key in colors:
                lines.append(f"{var}: {colors[key]};")
        return "\n".join(lines)

    def _load_theme_file(self, name: str) -> dict:
        # Check user themes dir first
        user_path = self._config.themes_dir / f"{name}.toml"
        if user_path.exists():
            with open(user_path, "rb") as f:
                return tomllib.load(f)

        # Fall back to builtin themes
        builtin_path = _BUILTIN_THEMES_DIR / f"{name}.toml"
        if builtin_path.exists():
            with open(builtin_path, "rb") as f:
                return tomllib.load(f)

        # Default to cogitator theme if requested theme not found
        fallback = _BUILTIN_THEMES_DIR / "cogitator.toml"
        if fallback.exists():
            with open(fallback, "rb") as f:
                return tomllib.load(f)

        return {}
