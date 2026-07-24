# Terminal Cogitator

Terminal Cogitator is a Warhammer 40,000–themed terminal emulator built as a real Textual
TUI application. It wraps an actual shell through a genuine pseudo-terminal (PTY) — unlike
a purely cosmetic "fake terminal" — and dresses the experience up as a 10,000-year-old
Adeptus Mechanicus Cogitator: command blocks get semantic highlighting, errors and help text
come back in archaic Mechanicus liturgy, and an optional Gemini-powered oracle can explain
commands and errors in (grudging) plain English.

## Features

- **Real PTY integration** — spawns and drives an actual shell process (via `ptyprocess`
  and `pyte`), so standard tools, interactive programs, and shell features work as expected.
- **WH40K personality layer** — an in-character "Cogitator" persona wraps responses,
  boot banners, and error messages in Mechanicus flavor text and mood states.
- **Optional Gemini AI integration** — natural-language-to-command translation, error
  explanations, and an "oracle" help overlay, backed by Google's Gemini API. Fully optional;
  the emulator works without an API key.
- **Session persistence** — command blocks and terminal snapshots are stored in a local
  SQLite database, enabling history/time-travel scrubbing across sessions.
- **Plugin system** — a hook-based plugin loader with builtin plugins for git-aware
  semantic highlighting and clickable path-opening; supports third-party plugins via
  Python entry points (`cogitator.plugins`).
- **Custom themes** — ships with `cogitator` and `dark_heresy` TOML-defined themes, loaded
  through a small theme engine.
- **Split panes and tabs** — vertical/horizontal splits, multiple tabs, and keyboard-driven
  workflow (see keybindings below).

## Tech Stack

- Python 3.11+
- [Textual](https://github.com/Textualize/textual) — TUI framework
- `ptyprocess` / `pyte` — real pseudo-terminal spawning and terminal-state emulation
- SQLite (via the standard library) — session/snapshot persistence
- `google-generativeai` — optional Gemini AI client
- `keyring` / `cryptography` — secure local storage of the Gemini API key
- `pytest` / `pytest-asyncio` — test suite

## Requirements

- Linux or macOS (real PTY support)
- Python 3.11 or newer
- (Optional) a Gemini API key for AI features

## Installation

```bash
git clone https://github.com/admirolltodd/terminal-cogitator-1.0-ubuntu.git
cd terminal-cogitator-1.0-ubuntu
pip install -e .
```

## Usage / How to Run

Launch the terminal:

```bash
cogitator
```

(Optional) securely store a Gemini API key in your system keychain to enable AI features:

```bash
cogitator --set-api-key
```

Other useful flags:

```bash
cogitator --version            # print version info
cogitator --no-personality      # suppress the WH40K personality layer
cogitator --config path/to.toml # use an alternate config file
```

Key bindings inside the app include `Ctrl+G` (natural-language command overlay),
`F1` (Cogitator help), `Ctrl+T` (new tab), `Ctrl+\` / `Ctrl+-` (split panes), and
`Ctrl+W` (close pane).

## Testing

The project has a 35-test `pytest` suite covering command blocks, persistence, personality,
plugins, and PTY session handling. All 35 tests currently pass:

```bash
pip install -e ".[dev]"
pytest
```

## License

MIT — see LICENSE.
