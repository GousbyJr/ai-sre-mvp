import json
import sys
import types
from pathlib import Path
from unittest.mock import patch

import pytest

from sre_agent.llm import ask_json
from sre_agent.locator import _resolve
from sre_agent.security import local_request_allowed, production_mode, redact, within_repository

def test_default_and_unknown_modes_fail_closed(monkeypatch):
    monkeypatch.delenv("SRE_MODE", raising=False)
    assert production_mode()
    monkeypatch.setenv("SRE_MODE", "prodution")
    assert production_mode()

def test_redaction_covers_common_credentials(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-configured-value")
    result = redact('Bearer abc123 password=needle api_key="sensitive" postgres://user:secret@host/db test-configured-value user@example.com', True)
    for secret in ("abc123", "needle", "sensitive", "secret@", "test-configured-value", "user@example.com"):
        assert secret not in result
    assert "[REDACTED]" in result and "[EMAIL]" in result

def test_model_request_is_redacted_before_provider(monkeypatch):
    captured = {}
    class Client:
        def __init__(self, **kwargs):
            self.messages = self
        def create(self, **kwargs):
            captured.update(kwargs)
            return types.SimpleNamespace(content=[types.SimpleNamespace(type="text", text="{}")], model="version")
    monkeypatch.setitem(sys.modules, "anthropic", types.SimpleNamespace(Anthropic=Client))
    monkeypatch.setenv("SRE_MODE", "local")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-real-test-key")
    result = ask_json("instructions", "password=secretvalue")
    assert result.status == "invalid_response"
    assert "secretvalue" not in json.dumps(captured)

def test_production_model_fails_closed(monkeypatch):
    monkeypatch.setenv("SRE_MODE", "production")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    assert ask_json("system", "password=example").status == "production_disabled"

def test_local_origin_and_host_validation():
    assert local_request_allowed("127.0.0.1:8000", "http://127.0.0.1:8000")
    assert not local_request_allowed("evil.example:8000", None)
    assert not local_request_allowed("localhost:8000", "https://evil.example")

def test_repository_scope_blocks_sibling_and_symlink(tmp_path: Path):
    root = tmp_path / "repo"
    root.mkdir()
    other = tmp_path / "other"
    other.mkdir()
    (other / "Outside.java").write_text("secret")
    with pytest.raises(ValueError):
        within_repository(root, other)
    try:
        (root / "Outside.java").symlink_to(other / "Outside.java")
    except OSError:
        pytest.skip("Creating symlinks is not available")
    assert _resolve(root.resolve(), "Outside.java") is None
