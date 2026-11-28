"""Local-mode safeguards. These are not an enterprise authentication system."""
from __future__ import annotations

import os
import re
from pathlib import Path
from urllib.parse import urlsplit

REDACTED = "[REDACTED]"
_PATTERNS = (
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?i)\b(Bearer\s+)[A-Za-z0-9._~+/=-]+"),
    re.compile(r"(?i)\b(api[_-]?key|access[_-]?token|refresh[_-]?token|password|passwd|secret|authorization)\b(\s*[:=]\s*['\"]?)([^\s'\",;]+)"),
    re.compile(r"\b(?:sk-ant-|sk-|ghp_|gho_|github_pat_|AKIA)[A-Za-z0-9_\-]{12,}\b"),
    re.compile(r"(?i)(\b[a-z][a-z0-9+.-]*://[^\s:/@]+:)[^\s/@]+(@)"),
)
_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")

def production_mode() -> bool:
    return os.getenv("SRE_MODE", "production").lower() != "local"

def redact(text: str, mask_pii: bool = False) -> str:
    for key in ("ANTHROPIC_API_KEY",):
        value = os.getenv(key, "")
        if value:
            text = text.replace(value, REDACTED)
    text = _PATTERNS[0].sub(REDACTED, text)
    text = _PATTERNS[1].sub(lambda m: m.group(1) + REDACTED, text)
    text = _PATTERNS[2].sub(lambda m: m.group(1) + m.group(2) + REDACTED, text)
    text = _PATTERNS[3].sub(REDACTED, text)
    text = _PATTERNS[4].sub(lambda m: m.group(1) + REDACTED + m.group(2), text)
    return _EMAIL.sub("[EMAIL]", text) if mask_pii else text

def within_repository(root: Path, requested: str | Path) -> Path:
    root = root.resolve(strict=True)
    try:
        path = Path(requested).expanduser().resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ValueError("Repository directory does not exist or is inaccessible.") from exc
    if path != root and root not in path.parents:
        raise ValueError("Repository is outside the configured local repository root.")
    if not path.is_dir():
        raise ValueError("Repository path must be a directory.")
    return path

def local_request_allowed(host: str, origin: str | None) -> bool:
    # Reject DNS rebinding and browser cross-origin POSTs; missing Origin supports
    # local CLI clients. This does not authenticate local users or other processes.
    parsed = urlsplit("http://" + host)
    if parsed.hostname not in ("localhost", "127.0.0.1", "::1"):
        return False
    if not origin:
        return True
    source = urlsplit(origin)
    return source.scheme == "http" and source.netloc == parsed.netloc
