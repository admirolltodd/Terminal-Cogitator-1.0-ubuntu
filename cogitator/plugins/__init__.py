"""Plugin system for Terminal Cogitator."""

from cogitator.plugins.base import CogitatorPlugin, PluginMetadata
from cogitator.plugins.hooks import HookBus
from cogitator.plugins.loader import PluginLoader

__all__ = ["CogitatorPlugin", "PluginMetadata", "HookBus", "PluginLoader"]
