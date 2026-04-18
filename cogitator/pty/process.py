"""PTY process management — async wrapper around ptyprocess."""

from __future__ import annotations

import asyncio
import os
import tempfile
from pathlib import Path
from typing import Callable, Awaitable

import ptyprocess


_RCFILE_TEMPLATE = """\
# Terminal Cogitator shell integration — auto-generated, do not edit.
# Source the user's real init file first.
if [ -f "$HOME/.bashrc" ]; then
    . "$HOME/.bashrc"
fi

# OSC 133 shell integration hooks
__cogitator_preexec() {{
    printf '\\033]133;C\\007'
}}
__cogitator_precmd() {{
    local __cog_exit=$?
    printf "\\033]133;D;${{__cog_exit}}\\007"
    # Report CWD via OSC 7 (used by many terminals)
    printf "\\033]7;file://${{HOSTNAME}}${{PWD}}\\007"
    printf '\\033]133;A\\007'
    return $__cog_exit
}}

# Install hooks
if [ -n "$BASH_VERSION" ]; then
    trap '__cogitator_preexec "$BASH_COMMAND"' DEBUG
    PROMPT_COMMAND='__cogitator_precmd'
fi

# Embed command start marker in PS1
PS1='\\033]133;B\\007'"$PS1"
"""


class PtyProcess:
    """Async wrapper around ptyprocess.PtyProcessUnicode.

    Spawns a shell with OSC 133 shell integration injected via --rcfile so
    every command boundary is signalled back through the PTY stream.
    """

    def __init__(self, shell: str = "/bin/bash", env: dict | None = None) -> None:
        self.shell = shell
        self.env = env or {}
        self._proc: ptyprocess.PtyProcessUnicode | None = None
        self._rcfile_path: str | None = None
        self._loop: asyncio.AbstractEventLoop | None = None

    async def spawn(self, cols: int = 80, rows: int = 24) -> None:
        self._loop = asyncio.get_event_loop()
        rcfile = self._build_rcfile()
        self._rcfile_path = rcfile

        merged_env = {**os.environ, **self.env}
        merged_env["TERM"] = "xterm-256color"
        merged_env["COLORTERM"] = "truecolor"

        cmd = [self.shell, "--rcfile", rcfile] if "bash" in self.shell else [self.shell]

        self._proc = ptyprocess.PtyProcessUnicode.spawn(
            cmd,
            dimensions=(rows, cols),
            env=merged_env,
        )

    async def write(self, data: str) -> None:
        if self._proc and self._proc.isalive():
            await self._loop.run_in_executor(None, self._proc.write, data)

    async def resize(self, cols: int, rows: int) -> None:
        if self._proc and self._proc.isalive():
            self._proc.setwinsize(rows, cols)

    async def read_chunk(self) -> str | None:
        """Read a chunk from the PTY. Returns None on EOF."""
        if not self._proc or not self._proc.isalive():
            return None
        try:
            data = await self._loop.run_in_executor(None, self._read_nonblocking)
            return data
        except EOFError:
            return None
        except Exception:
            return None

    def _read_nonblocking(self) -> str:
        """Blocking read with short timeout — runs in executor thread."""
        if self._proc:
            return self._proc.read(65536)
        return ""

    async def read_loop(self, callback: Callable[[str], Awaitable[None]]) -> None:
        """Run indefinitely reading from PTY and calling callback with each chunk."""
        while self._proc and self._proc.isalive():
            try:
                data = await asyncio.wait_for(
                    self._loop.run_in_executor(None, self._read_nonblocking),
                    timeout=0.05,
                )
                if data:
                    await callback(data)
            except asyncio.TimeoutError:
                continue
            except EOFError:
                break
            except Exception:
                await asyncio.sleep(0.01)

    def get_exit_code(self) -> int | None:
        if self._proc and not self._proc.isalive():
            return self._proc.exitstatus
        return None

    @property
    def is_alive(self) -> bool:
        return self._proc is not None and self._proc.isalive()

    async def terminate(self) -> None:
        if self._proc and self._proc.isalive():
            try:
                self._proc.terminate(force=True)
            except Exception:
                pass
        if self._rcfile_path:
            try:
                Path(self._rcfile_path).unlink(missing_ok=True)
            except Exception:
                pass

    def _build_rcfile(self) -> str:
        fd, path = tempfile.mkstemp(prefix="cogitator_rc_", suffix=".sh")
        with os.fdopen(fd, "w") as f:
            f.write(_RCFILE_TEMPLATE)
        return path
