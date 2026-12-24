#!/usr/bin/env python3
"""Mechanical CI guard for MeetFlow's Four-Layer Repository Documentation Architecture."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
SKIP = ("http://", "https://", "mailto:", "file://", "#")
AGENTS_MAX_BYTES = 6144
EXTRA_LAYER3_DOCS = (
    "backend/app/plugins/README.md",
    "plugins/ai-work-assistant/README.md",
)


def resolve_links(md: Path, errors: list[str]) -> set[Path]:
    out: set[Path] = set()
    rel_md = md.relative_to(ROOT).as_posix()
    for raw in LINK_RE.findall(md.read_text(encoding="utf-8")):
        href = raw.strip().split()[0].split("#", 1)[0]
        if not href or href.startswith(SKIP):
            continue
        target = (md.parent / href).resolve()
        if not target.exists():
            errors.append(f"broken relative link in {rel_md}: {raw}")
        out.add(target)
    return out


def list_layer3_docs() -> list[Path]:
    docs: set[Path] = set()
    proc = subprocess.run(
        ["git", "ls-files", "docs/*.md"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode == 0:
        for line in proc.stdout.splitlines():
            if line.strip():
                docs.add((ROOT / line.strip()).resolve())
    for disk_doc in (ROOT / "docs").glob("*.md"):
        docs.add(disk_doc.resolve())
    for rel in EXTRA_LAYER3_DOCS:
        candidate = (ROOT / rel).resolve()
        if candidate.is_file():
            docs.add(candidate)
    ledger = (ROOT / "docs/README.md").resolve()
    return sorted(doc for doc in docs if doc.is_file() and doc != ledger)


def main() -> int:
    errors: list[str] = []
    agents = ROOT / "AGENTS.md"
    ledger = ROOT / "docs/README.md"

    if not ledger.is_file():
        print("FAIL: missing docs/README.md", file=sys.stderr)
        return 1

    if not agents.is_file():
        errors.append("missing AGENTS.md")
    else:
        size = agents.stat().st_size
        if size > AGENTS_MAX_BYTES:
            errors.append(f"AGENTS.md exceeds {AGENTS_MAX_BYTES} bytes ({size} bytes)")
        agents_text = agents.read_text(encoding="utf-8")
        if "git rev-parse --show-superproject-working-tree" not in agents_text:
            errors.append("AGENTS.md missing upward superproject check")
        if ledger.resolve() not in resolve_links(agents, errors):
            errors.append("AGENTS.md does not link to docs/README.md")

    indexed = resolve_links(ledger, errors)
    layer3_docs = list_layer3_docs()
    for doc in layer3_docs:
        rel = doc.relative_to(ROOT).as_posix()
        if doc not in indexed:
            errors.append(f"orphan doc not linked in docs/README.md: {rel}")
        head = "\n".join(doc.read_text(encoding="utf-8").splitlines()[:10])
        if "Status:" not in head or "Authority:" not in head:
            errors.append(f"missing Status:/Authority: in first 10 lines: {rel}")

    if errors:
        print("FAIL:\n- " + "\n- ".join(errors), file=sys.stderr)
        return 1

    print(f"OK: {len(layer3_docs)} Layer 3 docs verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
