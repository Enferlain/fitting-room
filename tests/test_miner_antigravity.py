import json
import sqlite3

from fitting_room.miner.antigravity import read_antigravity
from fitting_room.miner.sessions import ASSISTANT, HUMAN, TOOL, iter_sessions


def varint(n: int) -> bytes:
    out = bytearray()
    while True:
        byte, n = n & 0x7F, n >> 7
        out.append(byte | (0x80 if n else 0))
        if not n:
            return bytes(out)


def field(number: int, value) -> bytes:
    if isinstance(value, int):
        return varint(number << 3) + varint(value)
    data = value.encode() if isinstance(value, str) else value
    return varint(number << 3 | 2) + varint(len(data)) + data


def nest(path: tuple[int, ...], value) -> bytes:
    """A message with ``value`` at field ``path``."""
    inner = field(path[-1], value)
    for number in reversed(path[:-1]):
        inner = field(number, inner)
    return inner


def make_store(root, conversations):
    (root / "conversations").mkdir(parents=True)
    summary = sqlite3.connect(root / "conversation_summaries.db")
    summary.execute(
        "CREATE TABLE conversation_summaries (conversation_id text, title text, "
        "workspace_uris text, nesting_depth integer, parent_conversation_id text, agent_name text)"
    )
    for cid, (depth, steps) in conversations.items():
        summary.execute(
            "INSERT INTO conversation_summaries VALUES (?, '', ?, ?, '', '')",
            (cid, json.dumps(["file:///home/u/Projects/repo"]), depth),
        )
        con = sqlite3.connect(root / "conversations" / f"{cid}.db")
        con.execute(
            "CREATE TABLE steps (idx integer, step_type integer, metadata blob, step_payload blob)"
        )
        for idx, (step_type, payload) in enumerate(steps):
            meta = nest((1, 1), 1797000000 + idx)
            con.execute("INSERT INTO steps VALUES (?, ?, ?, ?)", (idx, step_type, meta, payload))
        con.commit()
        con.close()
    summary.commit()
    summary.close()


def test_antigravity_reader(tmp_path):
    edit = nest((5, 4, 2), "edit_file") + nest(
        (140, 2, 3, 9, 2, 1), "file:///home/u/Projects/repo/src/a%20b.py"
    )
    run = nest((5, 4, 2), "run_command") + nest((140, 2, 3, 10, 3, 1), "pytest -q")
    steps = [
        (14, nest((5, 12), "id-1") + nest((19, 3, 1), "Fix the parser\n\nouter review: one bug")),
        (15, nest((5, 12), "id-2")),  # planner metadata only
        (132, run),
        (132, edit),
        (15, nest((20, 1), "Fixed the parser.")),
        (17, b"\xff\xfe"),  # unknown step type with a non-message payload
    ]
    make_store(tmp_path, {"main": (0, steps), "sub": (1, [(14, nest((19, 3, 1), "review"))])})
    before = (tmp_path / "conversations/main.db").stat().st_mtime_ns
    sessions = {s.session_id: s for s in read_antigravity(tmp_path)}
    assert (tmp_path / "conversations/main.db").stat().st_mtime_ns == before
    main = sessions["main"]
    assert main.source == "antigravity" and main.cwd == "/home/u/Projects/repo"
    assert not main.is_subagent and sessions["sub"].is_subagent
    assert [m.role for m in main.messages] == [HUMAN, TOOL, TOOL, ASSISTANT]
    assert main.human_messages[0].text.startswith("Fix the parser")
    assert main.messages[0].ts == "2026-12-11T14:40:00Z" and main.started == main.messages[0].ts
    tools = [(m.tool_name, m.tool_args) for m in main.messages if m.role == TOOL]
    assert tools == [("bash", "pytest -q"), ("edit", "/home/u/Projects/repo/src/a b.py")]
    assert main.messages[-1].text == "Fixed the parser."


def test_iter_sessions_includes_antigravity(tmp_path):
    make_store(tmp_path / "ag", {"c": (0, [(14, nest((19, 3, 1), "hello"))])})
    found = list(iter_sessions({"antigravity": tmp_path / "ag"}))
    assert [(s.source, s.session_id) for s in found] == [("antigravity", "c")]
