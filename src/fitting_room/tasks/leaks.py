"""Leak check for external tasks (external-task-track 3.3).

The private payload's answer files (expected answer, oracle, near-miss,
alternative) hold strings an agent must not be able to read. A string counts
only if the public upstream source at the pinned commit does not contain it, so
ordinary identifiers are not reported. The check then searches the materialized
snapshot, which includes ``visible/``, for those strings and for files named
like the private answer files.
"""

from __future__ import annotations

import io
import json
import re
import tarfile
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from fitting_room.tasks.materialize import _git
from fitting_room.tasks.upstream import read_manifest, upstream_clone

ANSWER_NAMES = re.compile(r"(expected|oracle|near[-_]miss|alternative)", re.IGNORECASE)
TOKEN = re.compile(rb"[A-Za-z0-9_][A-Za-z0-9_.:/-]{7,}")
MIN_LENGTH = 6


@dataclass
class LeakReport:
    strings: list[str]
    string_hits: dict[str, list[str]] = field(default_factory=dict)
    name_hits: list[str] = field(default_factory=list)

    @property
    def clean(self) -> bool:
        return not self.string_hits and not self.name_hits


def answer_files(task_dir: Path) -> list[Path]:
    files = []
    for part in ("tests", "solution"):
        root = task_dir / part
        if root.is_dir():
            files += [
                p for p in sorted(root.rglob("*")) if p.is_file() and ANSWER_NAMES.search(p.name)
            ]
    return files


def _json_strings(value, out: set[str]) -> None:
    if isinstance(value, dict):
        for v in value.values():
            _json_strings(v, out)
    elif isinstance(value, list):
        for v in value:
            _json_strings(v, out)
    elif isinstance(value, str) and len(value.strip()) >= MIN_LENGTH:
        out.add(value.strip())
    elif (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and len(repr(value)) >= MIN_LENGTH
    ):
        out.add(repr(value))


def candidate_strings(files: list[Path]) -> set[str]:
    found: set[str] = set()
    for path in files:
        data = path.read_bytes()
        try:
            _json_strings(json.loads(data), found)
        except (ValueError, UnicodeDecodeError):
            found.update(t.decode() for t in TOKEN.findall(data))
    return found


def _upstream_text(task_dir: Path) -> bytes:
    meta = tomllib.loads((task_dir / "task.toml").read_text())["metadata"]
    if meta.get("upstream") is None:
        return b""
    clone = upstream_clone(meta["repo"], meta["upstream"])
    archive = _git(
        clone,
        "archive",
        "--format=tar",
        meta["commit"],
        "--",
        *read_manifest(task_dir),
        binary=True,
    )
    chunks = []
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar.getmembers():
            if member.isfile():
                handle = tar.extractfile(member)
                if handle is not None:
                    chunks.append(handle.read())
    return b"\0".join(chunks)


def probe(task_dir: Path) -> LeakReport:
    """``[metadata] leak_allow`` lists strings the agent is meant to see, such as the
    options of a multiple-choice field in the visible answer template."""
    files = answer_files(task_dir)
    public = _upstream_text(task_dir)
    meta = tomllib.loads((task_dir / "task.toml").read_text())["metadata"]
    allowed = set(meta.get("leak_allow", []))
    strings = sorted(
        s for s in candidate_strings(files) if s.encode() not in public and s not in allowed
    )
    snapshot = task_dir / "environment/repo"
    report = LeakReport(strings)
    names = {p.name.lower() for p in files}
    for path in sorted(snapshot.rglob("*")):
        rel = path.relative_to(snapshot)
        if ".git" in rel.parts or not path.is_file() or path.is_symlink():
            continue
        if path.name.lower() in names:
            report.name_hits.append(rel.as_posix())
        data = path.read_bytes()
        hits = [s for s in strings if s.encode() in data]
        if hits:
            report.string_hits[rel.as_posix()] = hits
    return report
