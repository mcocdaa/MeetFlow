from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Literal

from app.domain.enums import ActionStatus
from app.errors import AppError


OutcomeKind = Literal["decision", "action", "question"]

_BRACKET_RE = re.compile(r"^\[([^\]]+)\]")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_LIST_PREFIX_RE = re.compile(r"^(?:[-*+]\s+|\d+[.)]\s+)")
_TRAILING_MENTION_RE = re.compile(r"\s+@([^\s@,;，；。]+)\s*$")


def _split_list_prefix(raw_line: str) -> tuple[str, str]:
    """Return (leading_whitespace_and_list_marker, stripped_content)."""
    leading_ws_len = len(raw_line) - len(raw_line.lstrip())
    leading_ws = raw_line[:leading_ws_len]
    remainder = raw_line[leading_ws_len:]
    match = _LIST_PREFIX_RE.match(remainder)
    if match:
        return leading_ws + match.group(0), remainder[match.end() :].strip()
    return leading_ws, remainder.strip()


@dataclass(frozen=True)
class TaggedOutcome:
    kind: OutcomeKind
    content: str
    source_tag_key: str
    status: ActionStatus = ActionStatus.open
    owner_name: str | None = None
    due_date: date | None = None


_TAGS: tuple[tuple[OutcomeKind, str], ...] = (
    ("decision", "@决策:"),
    ("decision", "@Decision:"),
    ("decision", "@decision:"),
    ("action", "@行动:"),
    ("action", "@Action:"),
    ("action", "@action:"),
    ("question", "@开放问题:"),
    ("question", "@问题:"),
    ("question", "@Question:"),
    ("question", "@question:"),
    ("question", "@OpenQuestion:"),
)

_ACTION_PREFIXES: tuple[str, ...] = ("@行动:", "@Action:", "@action:")


def parse_action_metadata(
    raw_payload: str,
) -> tuple[str, ActionStatus, str | None, date | None]:
    """Parse [status][@owner][due_date] from the beginning of raw action content."""
    text = raw_payload.strip().replace(r"\[", "[").replace(r"\]", "]")
    status = ActionStatus.open
    owner: str | None = None
    due_date_val: date | None = None

    while True:
        text = text.strip()
        match = _BRACKET_RE.match(text)
        if not match:
            break
        token = match.group(1).strip()
        token_lower = token.lower()

        if token.startswith("@"):
            owner = token[1:].strip()
        elif _DATE_RE.match(token):
            try:
                due_date_val = date.fromisoformat(token)
            except ValueError:
                break
        elif token_lower in ("todo", "open", "待办", "待开始"):
            status = ActionStatus.open
        elif token_lower in ("in_progress", "doing", "progress", "进行中"):
            status = ActionStatus.in_progress
        elif token_lower in ("done", "completed", "finish", "finished", "已完成", "完成"):
            status = ActionStatus.done
        elif token_lower in ("canceled", "cancelled", "已取消", "取消"):
            status = ActionStatus.canceled
        else:
            break

        text = text[match.end() :]

    text = text.strip()
    if owner is None:
        trailing_match = _TRAILING_MENTION_RE.search(text)
        if trailing_match:
            candidate_content = text[: trailing_match.start()].strip()
            if candidate_content:
                owner = trailing_match.group(1).strip()
                text = candidate_content

    return text, status, owner, due_date_val


def format_action_tag(
    *,
    content: str,
    status: ActionStatus | str = ActionStatus.open,
    owner: str | None = None,
    due_date: date | str | None = None,
    tag_prefix: str = "@行动:",
) -> str:
    """Format an ActionItem into the tag syntax @行动:[status][@owner][due_date] content."""
    status_str = status.value if hasattr(status, "value") else str(status)
    status_token = (
        "done"
        if status_str == "done"
        else (
            "in_progress"
            if status_str == "in_progress"
            else ("canceled" if status_str == "canceled" else "todo")
        )
    )
    parts = [f"[{status_token}]"]
    if owner:
        clean_owner = owner.lstrip("@").strip()
        if clean_owner:
            parts.append(f"[@{clean_owner}]")
    if due_date:
        due_str = due_date.isoformat() if hasattr(due_date, "isoformat") else str(due_date).strip()
        if due_str:
            parts.append(f"[{due_str}]")
    return f"{tag_prefix}{''.join(parts)} {content.strip()}"


def rewrite_action_in_notes(
    notes_markdown: str,
    source_tag_key: str,
    new_tag_line: str,
) -> str:
    """Rewrite the line corresponding to source_tag_key in notes_markdown."""
    try:
        target_index = int(source_tag_key.split(":", 1)[1])
    except (IndexError, ValueError):
        return notes_markdown

    lines = notes_markdown.splitlines(keepends=True)
    action_count = 0
    in_fence = False
    for idx, raw_line in enumerate(lines):
        stripped = raw_line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        leading, line = _split_list_prefix(raw_line)
        matched_prefix = next(
            (prefix for prefix in _ACTION_PREFIXES if line.startswith(prefix)),
            None,
        )
        if matched_prefix is not None:
            if action_count == target_index:
                ending = "\n" if raw_line.endswith("\n") else ""
                tag_line = new_tag_line
                if matched_prefix != "@行动:" and tag_line.startswith("@行动:"):
                    tag_line = f"{matched_prefix}{tag_line[len('@行动:'):]}"
                lines[idx] = f"{leading}{tag_line}{ending}"
                return "".join(lines)
            action_count += 1
    return notes_markdown


def parse_outcome_tags(markdown: str) -> list[TaggedOutcome]:
    """Parse the supported, one-per-line agenda outcome tags."""
    counters: dict[OutcomeKind, int] = {
        "decision": 0,
        "action": 0,
        "question": 0,
    }
    result: list[TaggedOutcome] = []
    in_fence = False
    for line_number, raw_line in enumerate(markdown.splitlines(), start=1):
        stripped = raw_line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        _, line = _split_list_prefix(raw_line)
        matched = next(
            ((kind, prefix) for kind, prefix in _TAGS if line.startswith(prefix)),
            None,
        )
        if matched is None:
            continue
        kind, prefix = matched
        raw_payload = line[len(prefix) :].strip()
        if not raw_payload or any(tag in raw_payload for _, tag in _TAGS):
            raise AppError(
                422,
                "invalid_agenda_outcome_tag",
                "议题成果标签必须每行填写一项非空内容",
                details={"line": line_number},
            )

        status = ActionStatus.open
        owner_name = None
        due_date_val = None
        if kind == "action":
            content, status, owner_name, due_date_val = parse_action_metadata(raw_payload)
            if not content or any(tag in content for _, tag in _TAGS):
                raise AppError(
                    422,
                    "invalid_agenda_outcome_tag",
                    "议题成果标签必须每行填写一项非空内容",
                    details={"line": line_number},
                )
        else:
            content = raw_payload

        source_tag_key = f"{kind}:{counters[kind]}"
        counters[kind] += 1
        result.append(
            TaggedOutcome(
                kind=kind,
                content=content,
                source_tag_key=source_tag_key,
                status=status,
                owner_name=owner_name,
                due_date=due_date_val,
            )
        )
    return result

