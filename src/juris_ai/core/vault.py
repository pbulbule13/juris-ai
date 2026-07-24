"""
Encrypted local matter vault.

A "matter" (the letter text, jurisdiction, parties, and analysis) is the most
sensitive data in the app, so it is stored **encrypted at rest** — never as
plaintext. Each matter is one Fernet-encrypted JSON file under a non-cloud-synced
directory. The symmetric key lives in the OS keystore (Windows Credential Manager
via DPAPI / macOS Keychain / libsecret), not on disk beside the data.

This is the v1 storage layer (per the plan's minimal cut). SQLite/SQLCipher can
replace it later without changing the calling code.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import keyring
from cryptography.fernet import Fernet, InvalidToken

from juris_ai.core.config import settings

_KEYRING_SERVICE = "juris-ai"
_KEYRING_USER = "vault-key"


class VaultError(RuntimeError):
    """Raised on vault key or decryption failures."""


def _get_or_create_key() -> bytes:
    """Fetch the vault key from the OS keystore, creating it on first use."""
    existing = keyring.get_password(_KEYRING_SERVICE, _KEYRING_USER)
    if existing:
        return existing.encode("utf-8")
    key = Fernet.generate_key()
    keyring.set_password(_KEYRING_SERVICE, _KEYRING_USER, key.decode("utf-8"))
    return key


class MatterVault:
    """Encrypted CRUD for matters, one file per matter."""

    def __init__(self, vault_dir: Path | None = None, key: bytes | None = None) -> None:
        self.dir = Path(vault_dir) if vault_dir else settings.vault_dir
        self.dir.mkdir(parents=True, exist_ok=True)
        self._fernet = Fernet(key or _get_or_create_key())

    def _path(self, matter_id: str) -> Path:
        # matter_id is a UUID string; guard against path traversal.
        safe = "".join(c for c in matter_id if c.isalnum() or c in "-_")
        if not safe:
            raise VaultError("Invalid matter id.")
        return self.dir / f"{safe}.matter.enc"

    def save(self, matter: dict[str, Any]) -> None:
        """Encrypt and persist a matter dict. Requires an ``id`` key."""
        matter_id = matter.get("id")
        if not matter_id:
            raise VaultError("Matter must have an 'id'.")
        blob = self._fernet.encrypt(json.dumps(matter).encode("utf-8"))
        self._path(str(matter_id)).write_bytes(blob)

    def load(self, matter_id: str) -> dict[str, Any]:
        """Decrypt and return a matter dict."""
        path = self._path(matter_id)
        if not path.exists():
            raise VaultError(f"Matter {matter_id} not found.")
        try:
            data = self._fernet.decrypt(path.read_bytes())
        except InvalidToken as exc:
            raise VaultError(
                "Could not decrypt matter — the vault key may have changed or the "
                "file is corrupt."
            ) from exc
        result: dict[str, Any] = json.loads(data)
        return result

    def list_ids(self) -> list[str]:
        """Return the ids of all stored matters."""
        return [p.name.removesuffix(".matter.enc") for p in self.dir.glob("*.matter.enc")]

    def list_summaries(self) -> list[dict[str, Any]]:
        """Return lightweight summaries (id, title, jurisdiction, created_at)."""
        out: list[dict[str, Any]] = []
        for mid in self.list_ids():
            try:
                m = self.load(mid)
            except VaultError:
                continue
            out.append(
                {
                    "id": m.get("id"),
                    "title": m.get("title"),
                    "jurisdiction": m.get("jurisdiction"),
                    "created_at": m.get("created_at"),
                    "analyzed": bool(m.get("analysis")),
                }
            )
        return sorted(out, key=lambda s: str(s.get("created_at")), reverse=True)

    def delete(self, matter_id: str) -> None:
        """Permanently remove a matter file."""
        path = self._path(matter_id)
        if path.exists():
            path.unlink()


_default: MatterVault | None = None


def get_vault() -> MatterVault:
    """Return a process-wide default vault instance."""
    global _default
    if _default is None:
        _default = MatterVault()
    return _default
