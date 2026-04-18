"""Configuration system for Terminal Cogitator."""

from cogitator.config.schema import (
    AppConfig,
    AIConfig,
    AppearanceConfig,
    CogitatorConfig,
    KeybindingsConfig,
    PluginsConfig,
    WorkspaceConfig,
)
from cogitator.config.loader import ConfigLoader
from cogitator.config.secrets import SecretsManager

__all__ = [
    "AppConfig",
    "AIConfig",
    "AppearanceConfig",
    "CogitatorConfig",
    "KeybindingsConfig",
    "PluginsConfig",
    "WorkspaceConfig",
    "ConfigLoader",
    "SecretsManager",
]
