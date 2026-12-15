from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]

# Keep host-path fragments split so raw pattern scans of this file stay clean.
_HOST_PATH_PATTERNS = (
    "/" + "home" + "/" + "mcocdaa",
    "/" + "Users" + "/",
    "C:" + "\\" + "Users" + "\\",
)

_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#]+)(?:#[^)]*)?\)")


def test_no_personal_host_paths_in_tracked_files():
    result = subprocess.run(
        ["git", "ls-files"],
        cwd=REPOSITORY_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    offenders: list[str] = []
    for rel_path in result.stdout.splitlines():
        path = REPOSITORY_ROOT / rel_path
        if not path.is_file() or path.is_symlink():
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for needle in _HOST_PATH_PATTERNS:
            if needle in content:
                offenders.append(f"{rel_path}: matched {needle!r}")
    assert not offenders, f"Tracked files contain personal host paths: {offenders}"


def test_agents_md_concise_and_claude_md_symlink():
    agents_md = REPOSITORY_ROOT / "AGENTS.md"
    claude_md = REPOSITORY_ROOT / "CLAUDE.md"
    lines = agents_md.read_text(encoding="utf-8").splitlines()
    assert len(lines) <= 80, f"AGENTS.md has {len(lines)} lines (>80)"
    assert claude_md.is_symlink(), "CLAUDE.md must be a symlink to AGENTS.md"
    assert os.readlink(claude_md) == "AGENTS.md"


def test_markdown_local_links_and_truthful_webhook_docs():
    doc_files = [
        REPOSITORY_ROOT / "README.md",
        REPOSITORY_ROOT / "README_CN.md",
        REPOSITORY_ROOT / "AGENTS.md",
        *sorted((REPOSITORY_ROOT / "docs").glob("*.md")),
    ]
    broken: list[str] = []
    for doc in doc_files:
        text = doc.read_text(encoding="utf-8")
        for match in _LINK_RE.finditer(text):
            target = match.group(1).strip()
            if not target or target.startswith(("http://", "https://", "mailto:")):
                continue
            resolved = (doc.parent / target).resolve()
            if not resolved.exists():
                broken.append(f"{doc.relative_to(REPOSITORY_ROOT)} -> {target}")
    assert not broken, f"Broken relative markdown links: {broken}"

    for readme in ("README.md", "README_CN.md"):
        content = (REPOSITORY_ROOT / readme).read_text(encoding="utf-8")
        assert "WeCom" not in content
        assert "企业微信" not in content
