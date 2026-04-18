"""CogitatorApp — the root Textual application."""

from __future__ import annotations

import asyncio
import uuid
from pathlib import Path
from typing import Any

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Vertical, VerticalScroll
from textual.widgets import Footer, Header, Static

from cogitator.ai.client import GeminiClient
from cogitator.config.loader import ConfigLoader
from cogitator.config.schema import AppConfig
from cogitator.persistence.db import Database
from cogitator.persistence.models import CommandBlockRecord, SnapshotRecord
from cogitator.persistence.session_store import SessionStore
from cogitator.personality.cogitator import CogitatorPersonality, CogitatorMoodState
from cogitator.plugins.base import AppContext
from cogitator.plugins.hooks import HookBus
from cogitator.plugins.loader import PluginLoader
from cogitator.pty.screen import CommandBoundary
from cogitator.themes.engine import ThemeEngine
from cogitator.widgets.command_block import CommandBlock
from cogitator.widgets.cogitator_oracle import CogitatorOracle
from cogitator.widgets.error_button import ErrorExplainButton
from cogitator.widgets.nl_overlay import NLOverlay
from cogitator.widgets.snapshot_scrubber import SnapshotScrubber
from cogitator.widgets.workspace import WorkspaceManager


class CogitatorApp(App):
    """Root Textual application for Terminal Cogitator."""

    TITLE = "Terminal Cogitator v1.0.0"
    CSS_PATH = str(Path(__file__).parent.parent / "cogitator.tcss")

    BINDINGS = [
        Binding("ctrl+g",          "nl_overlay",       "NL Command",       show=True),
        Binding("ctrl+shift+h",    "time_travel",      "Time Travel",      show=False),
        Binding("ctrl+backslash",  "split_vertical",   "Split",            show=False),
        Binding("ctrl+minus",      "split_horizontal", "Split H",          show=False),
        Binding("ctrl+t",          "new_tab",          "New Tab",          show=False),
        Binding("ctrl+w",          "close_pane",       "Close Pane",       show=False),
        Binding("f1",              "cogitator_help",   "Cogitator Help",   show=True),
        Binding("ctrl+shift+r",    "reload_config",    "Reload Config",    show=False),
        Binding("escape",          "dismiss_oracle",   "Dismiss",          show=False),
    ]

    def __init__(
        self,
        config_path: str | None = None,
        no_personality: bool = False,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self._config_path = Path(config_path) if config_path else None
        self._no_personality = no_personality

        # Initialized in on_mount
        self.config: AppConfig | None = None
        self.personality: CogitatorPersonality | None = None
        self.gemini_client: GeminiClient | None = None
        self.session_store: SessionStore | None = None
        self.hook_bus: HookBus | None = None
        self.plugin_loader: PluginLoader | None = None
        self._session_id: str = str(uuid.uuid4())
        self._block_count: int = 0
        self._snapshot_task: asyncio.Task | None = None

    # ── Composition ──────────────────────────────────────────────────────

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Vertical(id="main-container"):
            yield Static("", id="boot-banner")
            yield WorkspaceManager(
                config=AppConfig(),  # Placeholder; replaced after mount
                id="workspace",
            )
            with VerticalScroll(id="block-rail"):
                pass
            yield CogitatorOracle(
                personality=CogitatorPersonality(),  # Placeholder
                id="oracle",
            )
        yield Footer()

    # ── Lifecycle ────────────────────────────────────────────────────────

    async def on_mount(self) -> None:
        # 1. Load config
        loader = ConfigLoader(self._config_path)
        self.config = loader.load()

        # 2. Personality
        self.personality = CogitatorPersonality(no_personality=self._no_personality)
        self.personality.register_utterance_callback(self._handle_utterance)

        # 3. Theme
        theme = ThemeEngine(self.config)
        theme.load()

        # 4. Database + session
        db = Database(self.config.db_path)
        await db.initialize()
        self.session_store = SessionStore(db)
        session_rec = await self.session_store.create_session("default")
        self._session_id = session_rec.id

        # 5. AI client
        self.gemini_client = GeminiClient.from_config(
            self.config.ai, personality=self.personality
        )

        # 6. Update oracle widget with real client
        oracle = self.query_one("#oracle", CogitatorOracle)
        oracle._personality = self.personality
        oracle._client = self.gemini_client

        # 7. Plugins
        self.hook_bus = HookBus(_plugins=[])
        app_ctx = AppContext()
        app_ctx.session_id = self._session_id
        app_ctx.config = self.config
        app_ctx.gemini_client = self.gemini_client
        app_ctx._emit_utterance = self._handle_utterance
        self.plugin_loader = PluginLoader(self.config)
        plugins = self.plugin_loader.load_builtins(app_ctx)
        plugins += self.plugin_loader.load_enabled(app_ctx)
        for p in plugins:
            self.hook_bus.register(p)

        # 8. Replace workspace with properly configured one
        old_ws = self.query_one("#workspace", WorkspaceManager)
        new_ws = WorkspaceManager(
            config=self.config,
            session_store=self.session_store,
            id="workspace",
        )
        await old_ws.remove()
        await self.query_one("#main-container").mount(new_ws, before="#block-rail")

        # 9. Boot sequence
        await self._show_boot_sequence()

        # 10. Start periodic snapshot task
        self._snapshot_task = asyncio.create_task(self._periodic_snapshot())

    # ── Boot sequence ─────────────────────────────────────────────────────

    async def _show_boot_sequence(self) -> None:
        banner = self.query_one("#boot-banner", Static)
        lines = self.personality.get_startup_liturgy()
        for i, line in enumerate(lines):
            current = "\n".join(lines[: i + 1])
            banner.update(f"[bold red]{current}[/]")
            await asyncio.sleep(0.05)
        await asyncio.sleep(0.5)
        banner.update("")

    # ── Command block handling ────────────────────────────────────────────

    async def on_terminal_pane_command_completed(
        self, event: "TerminalPane.CommandCompleted"
    ) -> None:
        boundary = event.boundary
        if not boundary.command_text:
            return

        # Check for *Cogitator* prefix
        if boundary.command_text.startswith("*Cogitator*"):
            query = boundary.command_text[len("*Cogitator*"):].strip()
            oracle = self.query_one("#oracle", CogitatorOracle)
            asyncio.create_task(oracle.show_query_response(query))
            return

        self._block_count += 1
        self.personality.update_mood(
            "command_success" if boundary.succeeded else "command_error",
            exit_code=boundary.exit_code,
        )

        # Persist to DB
        if self.session_store:
            record = CommandBlockRecord(
                session_id=self._session_id,
                pane_id=event.pane_id,
                command_text=boundary.command_text,
                output_text=boundary.output_text,
                exit_code=boundary.exit_code,
                cwd=boundary.cwd,
                started_at=boundary.started_at,
                duration_ms=boundary.duration_ms,
            )
            asyncio.create_task(self.session_store.save_command_block(record))

        # Fire plugin hooks
        if self.hook_bus:
            asyncio.create_task(self.hook_bus.fire_completed(boundary))
            if not boundary.succeeded:
                asyncio.create_task(self.hook_bus.fire_error(boundary))

        # Add command block to block rail
        block = CommandBlock(
            boundary=boundary,
            block_id=str(uuid.uuid4())[:8],
            collapsed_by_default=self.config.appearance.command_block_collapsed_by_default
            if self.config else False,
        )
        rail = self.query_one("#block-rail")
        await rail.mount(block)
        rail.scroll_end(animate=False)

        # Personality utterance
        if not boundary.succeeded:
            utterance = self.personality.get_error_utterance(
                boundary.exit_code, boundary.command_text
            )
            self._handle_utterance(utterance, "error")
            # Show error explain button if AI available
            if self.gemini_client and self.config and self.config.ai.error_explain_enabled:
                btn = ErrorExplainButton(boundary)
                await rail.mount(btn)
        else:
            quip = self.personality.get_success_utterance(
                boundary.command_text, boundary.duration_ms
            )
            if quip:
                self._handle_utterance(quip, "success")

    async def on_command_block_explain_requested(
        self, event: CommandBlock.ExplainRequested
    ) -> None:
        oracle = self.query_one("#oracle", CogitatorOracle)
        asyncio.create_task(oracle.show_error_explanation(event.boundary))

    async def on_error_explain_button_explain_requested(
        self, event: ErrorExplainButton.ExplainRequested
    ) -> None:
        oracle = self.query_one("#oracle", CogitatorOracle)
        asyncio.create_task(oracle.show_error_explanation(event.boundary))

    # ── Actions ───────────────────────────────────────────────────────────

    async def action_nl_overlay(self) -> None:
        ws = self.query_one("#workspace", WorkspaceManager)
        active = ws.get_active_pane()
        cwd = active.get_cwd() if active else ""
        history = active.get_history() if active else []
        overlay = NLOverlay(
            gemini_client=self.gemini_client,
            personality=self.personality,
            cwd=cwd,
            history=history,
        )
        result = await self.push_screen_wait(overlay)
        if result and active:
            await active._session.write(result + "\r")

    async def action_time_travel(self) -> None:
        if not self.session_store:
            return
        snapshots = await self.session_store.get_snapshots(self._session_id)
        if not snapshots:
            self._handle_utterance(
                "++ERROR++ No memory-coil snapshots found. "
                "The past is unrecoverable. As are most things.",
                "error",
            )
            return
        await self.push_screen(SnapshotScrubber(snapshots=snapshots))

    async def action_split_vertical(self) -> None:
        ws = self.query_one("#workspace", WorkspaceManager)
        await ws.split_pane("vertical")
        self._handle_utterance(
            self.personality.get_split_message(), "info"
        )

    async def action_split_horizontal(self) -> None:
        ws = self.query_one("#workspace", WorkspaceManager)
        await ws.split_pane("horizontal")
        self._handle_utterance(
            self.personality.get_split_message(), "info"
        )

    async def action_new_tab(self) -> None:
        ws = self.query_one("#workspace", WorkspaceManager)
        await ws.new_workspace()

    async def action_close_pane(self) -> None:
        ws = self.query_one("#workspace", WorkspaceManager)
        await ws.close_active_pane()

    async def action_cogitator_help(self) -> None:
        oracle = self.query_one("#oracle", CogitatorOracle)
        asyncio.create_task(oracle.show_query_response(
            "Give me a brief help guide for using Terminal Cogitator, "
            "listing the key keybindings and the *Cogitator* prefix feature."
        ))

    async def action_dismiss_oracle(self) -> None:
        oracle = self.query_one("#oracle", CogitatorOracle)
        oracle.hide()

    async def action_reload_config(self) -> None:
        loader = ConfigLoader(self._config_path)
        self.config = loader.load()
        self._handle_utterance(
            "++CONFIG RELOAD++ Data-wafer re-parsed. "
            "New parameters absorbed into memory coils.",
            "info",
        )

    # ── Utterance injection ───────────────────────────────────────────────

    def _handle_utterance(self, text: str, level: str = "info") -> None:
        """Add a personality utterance widget to the block rail."""
        css_class = f"cogitator-utterance {level}"
        if level == "error":
            styled = f"[bold red]⚙ {text}[/]"
        elif level == "success":
            styled = f"[bold green]⚙ {text}[/]"
        else:
            styled = f"[italic cyan]⚙ {text}[/]"
        widget = Static(styled, classes=css_class)
        try:
            rail = self.query_one("#block-rail")
            asyncio.create_task(self._mount_utterance(rail, widget))
        except Exception:
            pass

    async def _mount_utterance(self, rail, widget: Static) -> None:
        await rail.mount(widget)
        rail.scroll_end(animate=False)

    # ── Periodic snapshot ─────────────────────────────────────────────────

    async def _periodic_snapshot(self) -> None:
        while True:
            await asyncio.sleep(300)  # Every 5 minutes
            if self.session_store:
                ws = self.query_one("#workspace", WorkspaceManager)
                layout = ws.serialize_layout()
                thumbnail = f"Commands: {self._block_count}"
                await self.session_store.take_snapshot(
                    session_id=self._session_id,
                    workspace_json=layout,
                    block_count=self._block_count,
                    thumbnail_text=thumbnail,
                )

    # ── Snapshot restore ──────────────────────────────────────────────────

    async def on_snapshot_scrubber_snapshot_selected(
        self, event: SnapshotScrubber.SnapshotSelected
    ) -> None:
        snap = event.snapshot
        if not self.session_store:
            return
        blocks = await self.session_store.get_blocks_up_to_snapshot(
            self._session_id, snap
        )
        rail = self.query_one("#block-rail")
        await rail.remove_children()
        for rec in blocks:
            from cogitator.pty.screen import CommandBoundary
            boundary = CommandBoundary(
                command_text=rec.command_text,
                output_lines=rec.output_text.splitlines(),
                exit_code=rec.exit_code,
                started_at=rec.started_at,
                ended_at=rec.started_at + rec.duration_ms / 1000,
                cwd=rec.cwd,
            )
            block = CommandBlock(boundary=boundary, block_id=rec.id[:8])
            await rail.mount(block)
        self._handle_utterance(
            self.personality.get_session_restore_message(), "info"
        )
