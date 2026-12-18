"""Read Antigravity conversations (~/.gemini/antigravity) as miner sessions.

Antigravity keeps one SQLite database per conversation under ``conversations/``.
Each row of ``steps`` holds a protobuf payload without a published schema, so this
reader walks the wire format and takes strings at field paths observed in the
store (December 2026 builds). ``conversation_summaries.db`` supplies each
conversation's workspace and whether it is a sub-agent. Everything is opened
read-only and immutable; unknown steps are skipped.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import unquote, urlparse

from fitting_room.miner.sessions import (
    ASSISTANT,
    HUMAN,
    TOOL,
    Message,
    Session,
    clean_human,
    is_injected,
)

# Step types and the field paths that carry their text.
USER_INPUT, MODEL_TURN, TOOL_CALL = 14, 15, 132
USER_TEXT = (19, 3, 1)
ASSISTANT_TEXT = (20, 1)
TOOL_NAME = (5, 4, 2)
TOOL_COMMAND = (140, 2, 3, 10, 3, 1)
TOOL_FILE = (140, 2, 3, 9, 2, 1)
CREATED = (1, 1)  # in steps.metadata: creation time, epoch seconds
# Antigravity tool names mapped to the names episode accounting understands.
TOOL_NAMES = {"run_command": "bash", "edit_file": "edit", "write_file": "write"}
ARGS_LIMIT = 300


def _varint(buf: bytes, i: int) -> tuple[int, int]:
    value = shift = 0
    while True:
        byte = buf[i]
        i += 1
        value |= (byte & 0x7F) << shift
        shift += 7
        if byte < 0x80:
            return value, i


def fields(
    buf: bytes, depth: int = 0, path: tuple[int, ...] = ()
) -> Iterator[tuple[tuple[int, ...], int | bytes]]:
    """Yield (field path, value) for every varint and length-delimited field.

    Length-delimited values are yielded as bytes and also walked as nested
    messages; a value that does not parse as a message ends that branch quietly.
    """
    i = 0
    try:
        while i < len(buf):
            key, i = _varint(buf, i)
            number, wire = key >> 3, key & 7
            if number == 0:
                return
            if wire == 0:
                value, i = _varint(buf, i)
                yield path + (number,), value
            elif wire == 1:
                i += 8
            elif wire == 5:
                i += 4
            elif wire == 2:
                size, i = _varint(buf, i)
                if i + size > len(buf):
                    return
                data = buf[i : i + size]
                i += size
                yield path + (number,), data
                if depth < 10:
                    yield from fields(data, depth + 1, path + (number,))
            else:
                return
    except IndexError:
        return


def _text(value) -> str | None:
    if not isinstance(value, bytes):
        return None
    try:
        text = value.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if text and all(ch.isprintable() or ch in "\n\t\r" for ch in text):
        return text
    return None


def first(buf: bytes, path: tuple[int, ...]) -> str | None:
    for p, value in fields(buf):
        if p == path and (text := _text(value)) is not None:
            return text
    return None


def created(metadata: bytes | None) -> str | None:
    for p, value in fields(metadata or b""):
        if p == CREATED and isinstance(value, int):
            return datetime.fromtimestamp(value, UTC).isoformat().replace("+00:00", "Z")
    return None


def _path(uri: str) -> str:
    return unquote(urlparse(uri).path) if uri.startswith("file://") else uri


def _summaries(root: Path) -> dict[str, dict]:
    db = root / "conversation_summaries.db"
    if not db.exists():
        return {}
    con = sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True)
    try:
        con.row_factory = sqlite3.Row
        return {
            r["conversation_id"]: dict(r)
            for r in con.execute(
                "SELECT conversation_id, title, workspace_uris, nesting_depth, "
                "parent_conversation_id, agent_name FROM conversation_summaries"
            )
        }
    finally:
        con.close()


def _cwd(summary: dict) -> str | None:
    try:
        uris = json.loads(summary.get("workspace_uris") or "[]")
    except json.JSONDecodeError:
        return None
    return _path(uris[0]) if uris else None


def read_conversation(db: Path, summary: dict | None = None) -> Session | None:
    summary = summary or {}
    con = sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True)
    try:
        rows = con.execute(
            "SELECT idx, step_type, metadata, step_payload FROM steps ORDER BY idx"
        ).fetchall()
    except sqlite3.DatabaseError:
        return None
    finally:
        con.close()
    sess = Session(
        source="antigravity",
        session_id=db.stem,
        path=str(db),
        cwd=_cwd(summary),
        is_subagent=bool(summary.get("nesting_depth") or summary.get("parent_conversation_id")),
        model=summary.get("agent_name") or None,
    )
    for idx, step_type, metadata, payload in rows:
        payload = payload or b""
        ts, ref = created(metadata), f"steps/{idx}"
        if step_type == USER_INPUT:
            text = first(payload, USER_TEXT)
            if text and not is_injected(text):
                sess.messages.append(Message(HUMAN, clean_human(text), ts, ref))
        elif step_type == MODEL_TURN:
            if text := first(payload, ASSISTANT_TEXT):
                sess.messages.append(Message(ASSISTANT, text, ts, ref))
        elif step_type == TOOL_CALL:
            name = first(payload, TOOL_NAME) or "tool"
            args = first(payload, TOOL_COMMAND) or ""
            if name in ("edit_file", "write_file"):
                args = _path(first(payload, TOOL_FILE) or "")
            sess.messages.append(
                Message(TOOL, "", ts, ref, TOOL_NAMES.get(name, name), args.strip()[:ARGS_LIMIT])
            )
    if not sess.messages:
        return None
    sess.started = next((m.ts for m in sess.messages if m.ts), None)
    return sess


def read_antigravity(root: Path) -> Iterator[Session]:
    """Yield one session per conversation database under ``root/conversations``."""
    summaries = _summaries(root)
    for db in sorted((root / "conversations").glob("*.db")):
        if s := read_conversation(db, summaries.get(db.stem)):
            yield s
