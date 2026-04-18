"""Tests for the plugin system."""

import asyncio
import pytest

from cogitator.plugins.base import AppContext, CogitatorPlugin, PluginMetadata
from cogitator.plugins.hooks import HookBus
from cogitator.pty.screen import CommandBoundary


class MockPlugin(CogitatorPlugin):
    metadata = PluginMetadata(name="mock-plugin")

    def __init__(self):
        self.loaded = False
        self.commands = []
        self.completions = []
        self.errors = []

    def on_load(self, app_context):
        super().on_load(app_context)
        self.loaded = True

    async def on_command(self, command, pane_id, cwd=""):
        self.commands.append(command)

    async def on_command_completed(self, boundary):
        self.completions.append(boundary.command_text)

    async def on_error(self, boundary):
        self.errors.append(boundary.exit_code)


def make_boundary(cmd="ls", exit_code=0):
    return CommandBoundary(
        command_text=cmd,
        output_lines=["output"],
        exit_code=exit_code,
        started_at=1000.0,
        ended_at=1001.0,
    )


def test_plugin_on_load():
    p = MockPlugin()
    ctx = AppContext()
    p.on_load(ctx)
    assert p.loaded
    assert p._app_context is ctx


@pytest.mark.asyncio
async def test_hookbus_fires_command():
    p = MockPlugin()
    p.on_load(AppContext())
    bus = HookBus(_plugins=[p])
    await bus.fire_command("git status", "pane-1")
    assert "git status" in p.commands


@pytest.mark.asyncio
async def test_hookbus_fires_completed():
    p = MockPlugin()
    p.on_load(AppContext())
    bus = HookBus(_plugins=[p])
    boundary = make_boundary("ls -la", 0)
    await bus.fire_completed(boundary)
    assert "ls -la" in p.completions


@pytest.mark.asyncio
async def test_hookbus_fires_error_only_on_failure():
    p = MockPlugin()
    p.on_load(AppContext())
    bus = HookBus(_plugins=[p])

    success = make_boundary("ls", 0)
    failure = make_boundary("badcmd", 127)

    await bus.fire_completed(success)
    await bus.fire_error(failure)

    assert len(p.errors) == 1
    assert p.errors[0] == 127


@pytest.mark.asyncio
async def test_hookbus_handles_exception_in_plugin():
    class BrokenPlugin(CogitatorPlugin):
        metadata = PluginMetadata(name="broken")
        async def on_command(self, command, pane_id, cwd=""):
            raise RuntimeError("I am malfunctioning")

    p = BrokenPlugin()
    p.on_load(AppContext())
    bus = HookBus(_plugins=[p])
    # Should not raise
    await bus.fire_command("ls", "pane-1")


@pytest.mark.asyncio
async def test_multiple_plugins_all_receive():
    p1 = MockPlugin()
    p2 = MockPlugin()
    for p in (p1, p2):
        p.on_load(AppContext())
    bus = HookBus(_plugins=[p1, p2])
    await bus.fire_command("pwd", "pane-1")
    assert "pwd" in p1.commands
    assert "pwd" in p2.commands
