"""Entry point for `cogitator` and `python -m cogitator`."""

from __future__ import annotations

import argparse
import sys


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="cogitator",
        description="Terminal Cogitator — WH40K Adeptus Mechanicus terminal emulator.",
    )
    parser.add_argument(
        "--set-api-key",
        action="store_true",
        help="Securely store your Gemini API key in the system keychain.",
    )
    parser.add_argument(
        "--version",
        action="store_true",
        help="Print version and exit.",
    )
    parser.add_argument(
        "--no-personality",
        action="store_true",
        help="Suppress WH40K personality layer (blasphemy).",
    )
    parser.add_argument(
        "--config",
        metavar="PATH",
        help="Path to an alternate config.toml file.",
    )
    args = parser.parse_args()

    if args.version:
        from cogitator import __version__
        print(f"Terminal Cogitator v{__version__} — Sanctified Build")
        print("++OMNISSIAH PROTECTS++")
        sys.exit(0)

    if args.set_api_key:
        _run_api_key_setup()
        sys.exit(0)

    _launch_app(args)


def _run_api_key_setup() -> None:
    from cogitator.config.secrets import SecretsManager
    SecretsManager().prompt_for_setup()


def _launch_app(args: argparse.Namespace) -> None:
    from cogitator.app import CogitatorApp
    app = CogitatorApp(
        config_path=args.config,
        no_personality=args.no_personality,
    )
    app.run()


if __name__ == "__main__":
    main()
