"""Tests for document extraction and the encrypted vault (no network)."""

import io
from pathlib import Path

import docx
import pytest
from cryptography.fernet import Fernet

from juris_ai.core.vault import MatterVault, VaultError
from juris_ai.documents.extract import extract_from_paste, extract_text


def test_extract_txt_and_paste() -> None:
    r = extract_text(b"Hello letter", "letter.txt")
    assert r.doc_type == "txt"
    assert "Hello letter" in r.text
    assert extract_from_paste("pasted").text == "pasted"


def test_extract_docx_roundtrip() -> None:
    d = docx.Document()
    d.add_paragraph("CEASE AND DESIST")
    d.add_paragraph("You must stop.")
    buf = io.BytesIO()
    d.save(buf)
    r = extract_text(buf.getvalue(), "letter.docx")
    assert r.doc_type == "docx"
    assert "CEASE AND DESIST" in r.text
    assert "You must stop." in r.text


def test_extract_unsupported_raises() -> None:
    with pytest.raises(ValueError):
        extract_text(b"data", "letter.xyz")


def test_vault_roundtrip_encrypts_at_rest(tmp_path: Path) -> None:
    key = Fernet.generate_key()
    vault = MatterVault(vault_dir=tmp_path, key=key)
    matter = {"id": "abc-123", "title": "Test", "letter_text": "SECRET NAME Jane Roe"}
    vault.save(matter)

    # The stored bytes must NOT contain the plaintext (encrypted at rest).
    raw = next(tmp_path.glob("*.matter.enc")).read_bytes()
    assert b"Jane Roe" not in raw
    assert b"SECRET NAME" not in raw

    loaded = vault.load("abc-123")
    assert loaded["letter_text"] == "SECRET NAME Jane Roe"
    assert vault.list_ids() == ["abc-123"]

    vault.delete("abc-123")
    assert vault.list_ids() == []
    with pytest.raises(VaultError):
        vault.load("abc-123")


def test_vault_wrong_key_fails_closed(tmp_path: Path) -> None:
    vault = MatterVault(vault_dir=tmp_path, key=Fernet.generate_key())
    vault.save({"id": "m1", "title": "x"})
    other = MatterVault(vault_dir=tmp_path, key=Fernet.generate_key())
    with pytest.raises(VaultError):
        other.load("m1")
