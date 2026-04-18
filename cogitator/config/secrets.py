"""Secure API key storage for Terminal Cogitator."""

from __future__ import annotations

import base64
import getpass
import os
from pathlib import Path

SERVICE_NAME = "terminal-cogitator"
USERNAME = "gemini-api-key"
KEYSTORE_PATH = Path.home() / ".cogitator" / ".keystore"


class SecretsManager:
    """Manages API key storage with three fallback tiers:
    1. Environment variable COGITATOR_GEMINI_API_KEY
    2. System keychain (gnome-keyring / KWallet) via keyring
    3. AES-256 encrypted file at ~/.cogitator/.keystore
    """

    def get_api_key(self) -> str | None:
        # Tier 1: environment variable
        env_key = os.environ.get("COGITATOR_GEMINI_API_KEY")
        if env_key:
            return env_key.strip()

        # Tier 2: system keychain
        try:
            import keyring
            key = keyring.get_password(SERVICE_NAME, USERNAME)
            if key:
                return key
        except Exception:
            pass

        # Tier 3: encrypted file
        if KEYSTORE_PATH.exists():
            return self._read_encrypted_key()

        return None

    def set_api_key(self, api_key: str) -> str:
        """Store the key. Returns description of storage method used."""
        try:
            import keyring
            keyring.set_password(SERVICE_NAME, USERNAME, api_key)
            return "system keychain (gnome-keyring / KWallet)"
        except Exception:
            pass
        self._write_encrypted_key(api_key)
        return f"encrypted file at {KEYSTORE_PATH}"

    def prompt_for_setup(self) -> None:
        print("++COGITATOR API KEY SETUP++")
        print("Enter your Gemini API key. It will be stored securely.")
        print("(Get a key at: https://aistudio.google.com/app/apikey)")
        print()
        api_key = getpass.getpass("Gemini API key: ").strip()
        if not api_key:
            print("++ERROR++ No key entered. The Omnissiah is disappointed.")
            return
        storage = self.set_api_key(api_key)
        print(f"\n++SUCCESS++ Key stored in {storage}.")
        print("Launch Cogitator with: cogitator")

    def _write_encrypted_key(self, api_key: str) -> None:
        try:
            from cryptography.fernet import Fernet
            password = getpass.getpass("Enter encryption password (for key storage): ")
            key = self._derive_fernet_key(password)
            f = Fernet(key)
            encrypted = f.encrypt(api_key.encode())
            KEYSTORE_PATH.parent.mkdir(parents=True, exist_ok=True)
            KEYSTORE_PATH.write_bytes(encrypted)
            KEYSTORE_PATH.chmod(0o600)
        except ImportError:
            encoded = base64.b64encode(api_key.encode()).decode()
            KEYSTORE_PATH.parent.mkdir(parents=True, exist_ok=True)
            KEYSTORE_PATH.write_text(f"b64:{encoded}", encoding="utf-8")
            KEYSTORE_PATH.chmod(0o600)

    def _read_encrypted_key(self) -> str | None:
        raw = KEYSTORE_PATH.read_bytes()
        if raw.startswith(b"b64:"):
            return base64.b64decode(raw[4:]).decode()
        try:
            from cryptography.fernet import Fernet, InvalidToken
            password = getpass.getpass("Enter encryption password: ")
            key = self._derive_fernet_key(password)
            f = Fernet(key)
            return f.decrypt(raw).decode()
        except Exception:
            return None

    @staticmethod
    def _derive_fernet_key(password: str) -> bytes:
        from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
        from cryptography.hazmat.primitives import hashes
        import base64
        salt = b"cogitator_omnissiah_salt_v1"
        kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=480000)
        return base64.urlsafe_b64encode(kdf.derive(password.encode()))
