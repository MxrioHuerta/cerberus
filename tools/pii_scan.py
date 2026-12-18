"""Secret / PII scanner for anything leaving the private home directory.

Two layers:
1. Pattern rules — things that are secrets or Mexican personal identifiers by shape.
2. *Known-value* rules — literal secret values read from the profile's ``.env`` and
   ``auth.json``. A leaked key usually appears as an opaque string that no regex
   recognises, so matching the actual values is what catches it.

A hit is a blocker by default (``export_public.py`` refuses to copy the file); ``--allow-hits``
downgrades to a warning for deliberate cases.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List

# --- pattern rules: (label, regex) --------------------------------------------------
PATTERNS: List[tuple[str, re.Pattern]] = [
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("openai_key", re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}")),
    ("groq_key", re.compile(r"\bgsk_[A-Za-z0-9]{20,}")),
    ("anthropic_key", re.compile(r"\bsk-ant-[A-Za-z0-9_\-]{20,}")),
    ("aws_key", re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("slack_token", re.compile(r"\bxox[abprs]-[0-9A-Za-z\-]{10,}")),
    ("github_token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}")),
    ("telegram_bot_token", re.compile(r"\b\d{8,12}:[A-Za-z0-9_\-]{30,}\b")),
    ("bearer", re.compile(r"(?i)\bBearer\s+[A-Za-z0-9_\-\.]{25,}")),
    # Mexican identifiers — deliberately strict to keep false positives out.
    ("curp", re.compile(r"\b[A-Z]{4}\d{6}[HM][A-Z]{5}[A-Z0-9]\d\b")),
    ("rfc", re.compile(r"\b[A-ZÑ&]{3,4}\d{6}[A-Z0-9]{3}\b")),
    ("mx_phone", re.compile(r"\+?52[\s\-]?1?[\s\-]?\d{3}[\s\-]?\d{3}[\s\-]?\d{4}\b")),
    ("email", re.compile(r"\b[\w\.\-\+]+@[\w\-]+\.[\w\.\-]+\b")),
    # Cloudflare account / zone ids: 32 lowercase hex chars.
    ("cloudflare_account_id", re.compile(r"\b[0-9a-f]{32}\b")),
]

# Values that are fine in a public repo (documentation placeholders, contact address).
ALLOWED_LITERALS = {
    "mariohuertaolivares404@gmail.com",   # already published on his CV and portfolio
    "otra@gmail.com",                      # generic placeholder used in examples
}

# Redactions applied to exported copies, so the live profile is never edited.
# (rule label -> placeholder)
REDACTIONS: dict[str, str] = {
    "cloudflare_account_id": "<account-id>",
    "email": "<email-redacted>",
}


MIN_SECRET_VALUE_LEN = 16


@dataclass
class Hit:
    path: str
    line: int
    rule: str
    excerpt: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line} [{self.rule}] {self.excerpt}"


def load_known_secrets(home: Path) -> List[tuple[str, str]]:
    """Literal secret values from .env and auth.json, for exact-match detection."""
    known: List[tuple[str, str]] = []
    for env_name in (".env", ".env.local"):
        env_path = home / env_name
        if not env_path.is_file():
            continue
        try:
            for raw in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                _, _, value = line.partition("=")
                value = value.strip().strip('"').strip("'")
                if len(value) >= MIN_SECRET_VALUE_LEN and not value.startswith("$"):
                    known.append((f"{env_name}:{line.split('=')[0].strip()}", value))
        except OSError:
            pass
    auth = home / "auth.json"
    if auth.is_file():
        try:
            data = json.loads(auth.read_text(encoding="utf-8", errors="replace"))
        except Exception:
            data = {}

        def walk(node, prefix=""):
            if isinstance(node, dict):
                for k, v in node.items():
                    walk(v, f"{prefix}.{k}" if prefix else str(k))
            elif isinstance(node, list):
                for i, v in enumerate(node):
                    walk(v, f"{prefix}[{i}]")
            elif isinstance(node, str) and len(node) >= MIN_SECRET_VALUE_LEN:
                known.append((f"auth.json:{prefix}", node))

        walk(data)
    return known


def scan_text(text: str, path: str, known: Iterable[tuple[str, str]] = ()) -> List[Hit]:
    hits: List[Hit] = []
    lines = text.splitlines()
    for idx, line in enumerate(lines, 1):
        for label, rx in PATTERNS:
            for m in rx.finditer(line):
                found = m.group(0)
                if found in ALLOWED_LITERALS or any(a in found for a in ALLOWED_LITERALS):
                    continue
                hits.append(Hit(path, idx, label, _redact(found)))
        for label, value in known:
            if value and value in line:
                hits.append(Hit(path, idx, f"known_secret:{label}", _redact(value)))
    return hits


def redact(text: str, known: Iterable[tuple[str, str]] = ()) -> tuple[str, list[str]]:
    """Return ``(clean_text, redactions_applied)``.

    Order matters: known secret values are replaced first, because an opaque key can also look
    like a plausible email or hex id and must be attributed to its own env var, not the generic
    placeholder. The exported copy is what gets cleaned — the live profile is never edited.
    """
    applied: list[str] = []
    for label, value in known:
        if value and value in text:
            text = text.replace(value, "${" + label.split(":")[-1] + "}")
            applied.append(f"known_secret:{label}")
    for rule_label, rx in PATTERNS:
        placeholder = REDACTIONS.get(rule_label)
        if not placeholder:
            continue

        def _sub(m: "re.Match[str]", _pl: str = placeholder, _lbl: str = rule_label) -> str:
            found = m.group(0)
            if found in ALLOWED_LITERALS:
                return found
            applied.append(f"{_lbl}:{_redact(found)}")
            return _pl

        text = rx.sub(_sub, text)
    return text, applied


def _redact(value: str) -> str:
    if len(value) <= 8:
        return "*" * len(value)
    return f"{value[:4]}…{value[-3:]} ({len(value)} chars)"


def scan_file(path: Path, known: Iterable[tuple[str, str]] = ()) -> List[Hit]:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    return scan_text(text, str(path), known)
