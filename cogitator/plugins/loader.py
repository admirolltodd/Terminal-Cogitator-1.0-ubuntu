"""Plugin discovery via importlib.metadata entry_points."""

from __future__ import annotations

import importlib.metadata
from typing import TYPE_CHECKING

from cogitator.plugins.base import AppContext, CogitatorPlugin

if TYPE_CHECKING:
    from cogitator.config.schema import AppConfig


ENTRY_POINT_GROUP = "cogitator.plugins"


class PluginLoader:
    def __init__(self, config: "AppConfig") -> None:
        self._config = config
        self._loaded: dict[str, CogitatorPlugin] = {}

    def discover_all(self) -> dict[str, type[CogitatorPlugin]]:
        """Return all available plugin classes keyed by entry-point name."""
        available: dict[str, type[CogitatorPlugin]] = {}
        try:
            eps = importlib.metadata.entry_points(group=ENTRY_POINT_GROUP)
        except Exception:
            return available
        for ep in eps:
            try:
                cls = ep.load()
                if isinstance(cls, type) and issubclass(cls, CogitatorPlugin):
                    available[ep.name] = cls
            except Exception as e:
                print(f"[cogitator] Failed to load plugin '{ep.name}': {e}")
        return available

    def load_enabled(self, app_context: AppContext) -> list[CogitatorPlugin]:
        """Instantiate and on_load() only the plugins listed in config."""
        available = self.discover_all()
        instances: list[CogitatorPlugin] = []
        for name in self._config.plugins.enabled:
            if name in available:
                try:
                    instance = available[name]()
                    instance.on_load(app_context)
                    self._loaded[name] = instance
                    instances.append(instance)
                except Exception as e:
                    print(f"[cogitator] Failed to initialize plugin '{name}': {e}")
            else:
                print(f"[cogitator] Plugin '{name}' not found. Is it installed?")
        return instances

    def load_builtins(self, app_context: AppContext) -> list[CogitatorPlugin]:
        """Always load built-in plugins regardless of config."""
        builtins = []
        for entry_point_name in ("git-semantic", "path-opener"):
            available = self.discover_all()
            if entry_point_name in available:
                try:
                    instance = available[entry_point_name]()
                    instance.on_load(app_context)
                    self._loaded[entry_point_name] = instance
                    builtins.append(instance)
                except Exception as e:
                    print(f"[cogitator] Failed to load builtin '{entry_point_name}': {e}")
        return builtins

    def unload_all(self) -> None:
        for plugin in self._loaded.values():
            try:
                plugin.on_unload()
            except Exception:
                pass
        self._loaded.clear()
