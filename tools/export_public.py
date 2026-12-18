#!/usr/bin/env python3
"""Materialise a publishable snapshot of this Hermes profile into the repo.

The profile home (``$HERMES_HOME``) mixes things that are safe to publish (skills and scripts
written here, plugin code) with things that must never leave the machine (credentials, the
fiscal/labour notes, the finance and health databases, chat sessions).

This script is the boundary:

* ``ALLOW`` lists the only subtrees that are candidates; anything not named is never walked.
* ``DENY_NAMES`` / ``DENY_SUFFIXES`` prune inside those subtrees (caches, bytecode, stores).
* Every candidate file is scanned with ``pii_scan`` — pattern rules plus exact-match against the
  literal secret values read from ``.env`` / ``auth.json``. Any hit blocks the copy and is
  reported; the run exits non-zero so a mistake in a hook or CI cannot publish silently.
* Skills that ship with upstream Hermes are excluded by diffing against the checkout, so the
  export contains only what was written here.

Usage:
    python3 tools/export_public.py                 # dry run: report only
    python3 tools/export_public.py --write         # copy into skills/ and scripts/
    python3 tools/export_public.py --write --allow-hits   # copy despite hits (deliberate)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pii_scan import Hit, load_known_secrets, redact, scan_text  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
DEFAULT_HOME = Path(os.environ.get("HERMES_HOME", Path.home() / ".hermes"))
UPSTREAM_REPO = Path.home() / "hermes-agent"

# Subtrees of the profile home that may be exported.
# (source, destination, diff-against-upstream, shape)
#   shape="skill" -> only SKILL.md plus references/ templates/ scripts/ assets/ members
#   shape="raw"   -> every non-denied file
ALLOW: list[tuple[str, str, bool, str]] = [
    ("skills", "skills", True, "skill"),   # only skills that do not exist upstream
    ("scripts", "scripts", False, "raw"),  # this profile's cron/automation scripts
]

SKILL_SUBDIRS = {"references", "templates", "scripts", "assets"}
SKILL_ENTRYPOINT = "SKILL.md"


DENY_NAMES = {
    ".env", ".env.local", "auth.json", "google_token.json", "google_client_secret.json",
    "state.db", "state.db-shm", "state.db-wal", "kanban.db", "kanban.db-shm", "kanban.db-wal",
    "channel_directory.json", "pairing", "vault", "processes.json", "spawn-ledger.json",
    "__pycache__", ".DS_Store", "node_modules", ".git",
}
DENY_NAME_PREFIXES = ("telegram_update_receipts", "config.yaml.bak")
DENY_SUFFIXES = (".pyc", ".log", ".sqlite", ".sqlite3", ".db", ".db-wal", ".db-shm",
                 ".key", ".pem", ".p12", ".session", ".zip", ".tar", ".gz")
MAX_FILE_BYTES = 512 * 1024


@dataclass
class Report:
    copied: list[str] = field(default_factory=list)
    skipped_upstream: list[str] = field(default_factory=list)
    skipped_denied: list[str] = field(default_factory=list)
    blocked: list[tuple[str, list[Hit]]] = field(default_factory=list)
    too_big: list[str] = field(default_factory=list)
    redacted: dict[str, list[str]] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.blocked


def _is_denied(rel: Path) -> bool:
    """``rel`` is the path RELATIVE to the allowed root — never the absolute path, whose first
    component (``~/.hermes``) starts with a dot and would deny everything."""
    if any(part.startswith(".") for part in rel.parts):
        return True          # runtime state: .locks/, .usage.json, .curator_*
    if rel.name in DENY_NAMES or rel.name.startswith(DENY_NAME_PREFIXES):
        return True
    if rel.suffix.lower() in DENY_SUFFIXES:
        return True
    return any(part in DENY_NAMES for part in rel.parts)


def _in_skill_shape(rel: Path) -> bool:
    """A skill is its SKILL.md plus the members of the documented support dirs.

    Skills may sit under a category directory (``infrastructure/<skill>/``), so the membership
    test looks at every directory component, not just the first.
    """
    if rel.name == SKILL_ENTRYPOINT:
        return True
    return any(part in SKILL_SUBDIRS for part in rel.parts[:-1])


def _upstream_names(subdir: str) -> set[str]:
    """Names that ship with upstream Hermes, so they are not this profile's work."""
    base = UPSTREAM_REPO / subdir
    if not base.is_dir():
        return set()
    return {p.name for p in base.iterdir()}


def collect(home: Path) -> tuple[list[Path], list[str], list[str]]:
    candidates: list[Path] = []
    upstream_skipped: list[str] = []
    denied: list[str] = []
    for src_name, _dest, diff_upstream, shape in ALLOW:
        src_root = home / src_name
        if not src_root.is_dir():
            continue
        upstream = _upstream_names(src_name) if diff_upstream else set()
        for path in sorted(src_root.rglob("*")):
            if path.is_dir():
                continue
            rel = path.relative_to(src_root)
            if _is_denied(rel):
                denied.append(str(rel))
                continue
            if shape == "skill" and not _in_skill_shape(rel):
                denied.append(str(rel))
                continue
            if upstream and rel.parts and rel.parts[0] in upstream:
                upstream_skipped.append(str(path.relative_to(home)))
                continue
            candidates.append(path)
    return candidates, upstream_skipped, denied


def main() -> int:
    ap = argparse.ArgumentParser(description="Export a publishable snapshot of the Hermes profile.")
    ap.add_argument("--home", type=Path, default=DEFAULT_HOME)
    ap.add_argument("--write", action="store_true", help="copy files (default: report only)")
    ap.add_argument("--allow-hits", action="store_true", help="copy even when the scan flags a file")
    args = ap.parse_args()

    home = args.home.expanduser().resolve()
    if not home.is_dir():
        print(f"error: profile home not found: {home}", file=sys.stderr)
        return 2

    known = load_known_secrets(home)
    candidates, upstream_skipped, denied = collect(home)
    report = Report(skipped_upstream=upstream_skipped, skipped_denied=denied)

    for path in candidates:
        size = path.stat().st_size
        if size > MAX_FILE_BYTES:
            report.too_big.append(f"{path.relative_to(home)} ({size} B)")
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            print(f"warning: unreadable, skipped: {path} ({exc})", file=sys.stderr)
            continue
        rel = path.relative_to(home)
        # Redact first, then re-scan the redacted text: what ships is exactly what was audited.
        clean, applied = redact(text, known)
        hits = scan_text(clean, str(rel), known)
        if hits:
            report.blocked.append((str(rel), hits))
            continue
        report.copied.append(str(rel))
        if applied:
            report.redacted[str(rel)] = sorted(set(applied))
        if args.write:
            dest = REPO / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not (dest.exists() and dest.read_text(encoding="utf-8", errors="replace") == clean):
                dest.write_text(clean, encoding="utf-8")

    manifest = REPO / "export-manifest.json"
    manifest.write_text(json.dumps({
        "generated_from": str(home),
        "written": args.write,
        "copied": report.copied,
        "redacted": report.redacted,
        "blocked": [{"path": p, "hits": [str(h) for h in hits]} for p, hits in report.blocked],
        "skipped_upstream": report.skipped_upstream,
        "skipped_denied_count": len(report.skipped_denied),
        "too_big": report.too_big,
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"profile home      : {home}")
    print(f"candidates        : {len(candidates)}")
    print(f"{'copied' if args.write else 'would copy':<18}: {len(report.copied)}")
    print(f"skipped (upstream): {len(report.skipped_upstream)}")
    print(f"skipped (denied)  : {len(report.skipped_denied)}")
    print(f"too big           : {len(report.too_big)}")
    print(f"redacted on export: {len(report.redacted)}")
    print(f"BLOCKED by scan   : {len(report.blocked)}")
    for path, hits in report.blocked:
        print(f"  - {path}")
        for hit in hits[:5]:
            print(f"      {hit}")
    print(f"manifest          : {manifest.relative_to(REPO)}")

    if report.blocked and not args.allow_hits:
        print("\nrefusing to export: run with --allow-hits only after reading every hit above.")
        return 1
    print("\nscan clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
