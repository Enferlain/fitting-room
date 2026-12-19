"""Upstream mode of `fr task materialize` (external-task-track design D2).

An external task names a public upstream repository and a full commit in
``[metadata]`` (``source = "upstream"``, ``repo``, ``upstream``, ``commit``). Its
tracked ``manifest.txt`` lists the upstream paths the trial receives, one per line
(directories allowed, ``#`` comments). ``visible/`` holds everything else the agent
sees (instruction copy, fixtures, answer template, staged edits) and overrides
upstream files of the same path. ``digests.sha256`` records the SHA-256 of every
file in the finished snapshot, in ``sha256sum`` format, and materialization fails
unless the snapshot matches it exactly: that proves the port is faithful.

The upstream is cloned once, bare, into ``$FR_REPOS_DIR/external/<repo>``.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import shutil
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

from fitting_room.store import StoreError, component
from fitting_room.tasks.materialize import (
    RECORD,
    STRIP_NAMES,
    Materialized,
    MaterializeError,
    _git,
    _initialize_snapshot,
    _inside_repo,
    _publish_snapshot,
    repos_base,
)

MANIFEST = "manifest.txt"
VISIBLE = "visible"
DIGESTS = "digests.sha256"
COMMIT = re.compile(r"[0-9a-f]{40}")


def upstream_clone(repo: str, url: str) -> Path:
    """The bare clone of ``url`` under ``$FR_REPOS_DIR/external``, created on first use."""
    try:
        name = component(repo)
    except StoreError as exc:
        raise MaterializeError(str(exc)) from exc
    clone = repos_base() / "external" / name
    if not clone.exists():
        clone.parent.mkdir(parents=True, exist_ok=True)
        _git(clone.parent, "clone", "--bare", "--quiet", url, name)
    return clone


def _resolve(clone: Path, repo: str, commit: str) -> str:
    def present() -> bool:
        try:
            _git(clone, "cat-file", "-e", f"{commit}^{{commit}}")
        except MaterializeError:
            return False
        return True

    if not present():
        try:
            _git(clone, "fetch", "--quiet", "origin")
        except MaterializeError:
            pass
        if not present():
            raise MaterializeError(f"upstream clone of {repo} has no commit {commit}")
    return commit


def read_manifest(task_dir: Path, *, allow_empty: bool = False) -> list[str]:
    path = task_dir / MANIFEST
    if not path.is_file():
        raise MaterializeError(f"{task_dir} needs {MANIFEST} (upstream paths, one per line)")
    paths = []
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        p = PurePosixPath(line.rstrip("/"))
        if p.is_absolute() or ".." in p.parts or str(p) in ("", "."):
            raise MaterializeError(f"{MANIFEST}: unsafe path {line!r}")
        paths.append(str(p))
    if not paths and not allow_empty:
        raise MaterializeError(f"{MANIFEST} lists no paths")
    return paths


def read_digests(task_dir: Path) -> dict[str, str]:
    path = task_dir / DIGESTS
    digests = {}
    for n, raw in enumerate(path.read_text().splitlines(), 1):
        if not raw.strip():
            continue
        digest, sep, name = raw.partition("  ")
        if not sep or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise MaterializeError(f"{DIGESTS}:{n}: expected '<sha256>  <path>'")
        digests[name] = digest
    return digests


def snapshot_digests(snapshot: Path) -> dict[str, str]:
    return {
        p.relative_to(snapshot).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(snapshot.rglob("*"))
        if p.is_file() and not p.is_symlink() and ".git" not in p.relative_to(snapshot).parts
    }


def _overlay(visible: Path, snapshot: Path) -> int:
    count = 0
    for src in sorted(visible.rglob("*")):
        rel = src.relative_to(visible)
        if src.is_symlink():
            raise MaterializeError(f"{VISIBLE}/{rel.as_posix()} is a symlink")
        if src.is_dir():
            continue
        if rel.name in STRIP_NAMES:
            raise MaterializeError(f"{VISIBLE}/{rel.as_posix()} is a never-copied name")
        dest = snapshot / rel
        if dest.is_symlink() or dest.is_dir():
            raise MaterializeError(f"{VISIBLE}/{rel.as_posix()} replaces a non-file upstream path")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, dest)  # keeps the executable bit (probe scripts)
        count += 1
    return count


def _check_digests(expected: dict[str, str], actual: dict[str, str]) -> None:
    changed = sorted(p for p in expected.keys() & actual.keys() if expected[p] != actual[p])
    missing = sorted(expected.keys() - actual.keys())
    extra = sorted(actual.keys() - expected.keys())
    if changed or missing or extra:
        parts = []
        for label, names in (
            ("digest differs", changed),
            ("missing", missing),
            ("unexpected", extra),
        ):
            if names:
                shown = ", ".join(names[:10]) + (
                    f" (+{len(names) - 10} more)" if len(names) > 10 else ""
                )
                parts.append(f"{label}: {shown}")
        raise MaterializeError(f"snapshot does not match {DIGESTS}; " + "; ".join(parts))


def materialize_upstream(
    task_dir: Path, meta: dict, *, write_digests: bool = False
) -> Materialized:
    repo, url, commit = meta.get("repo"), meta.get("upstream"), meta.get("commit")
    # A task built only from visible/ (author-written code over pinned libraries) names
    # no upstream, no commit and no manifest paths.
    visible_only = url is None and commit is None
    if not repo or (
        not visible_only
        and (not url or not isinstance(commit, str) or not COMMIT.fullmatch(commit))
    ):
        raise MaterializeError(
            f"{task_dir}/task.toml needs [metadata] repo, upstream and a full 40-hex commit"
        )
    paths = read_manifest(task_dir, allow_empty=visible_only)
    if visible_only and paths:
        raise MaterializeError(f"{MANIFEST} lists upstream paths but no upstream is named")
    if not write_digests and not (task_dir / DIGESTS).is_file():
        raise MaterializeError(f"{task_dir} has no {DIGESTS}; record it with --write-digests")
    if visible_only:
        buffer = io.BytesIO()
        tarfile.open(fileobj=buffer, mode="w").close()
        archive = buffer.getvalue()
    else:
        clone = upstream_clone(repo, url)
        _resolve(clone, repo, commit)
        archive = _git(clone, "archive", "--format=tar", commit, "--", *paths, binary=True)
    env = task_dir / "environment"
    env.mkdir(parents=True, exist_ok=True)
    stripped: list[str] = []
    files = 0
    with tempfile.TemporaryDirectory(prefix=".materialize-", dir=env) as tmp:
        staging = Path(tmp)
        snapshot = staging / "repo"
        snapshot.mkdir()
        with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
            members = []
            for member in tar.getmembers():
                name = PurePosixPath(member.name)
                if name.name in STRIP_NAMES or (
                    (member.issym() or member.islnk()) and not _inside_repo(member)
                ):
                    stripped.append(member.name)
                    continue
                members.append(member)
                files += member.isfile()
            tar.extractall(snapshot, members=members, filter="data")
        visible = task_dir / VISIBLE
        overlaid = _overlay(visible, snapshot) if visible.is_dir() else 0
        actual = snapshot_digests(snapshot)
        if write_digests:
            (task_dir / DIGESTS).write_text("".join(f"{d}  {p}\n" for p, d in actual.items()))
        else:
            _check_digests(read_digests(task_dir), actual)
        _initialize_snapshot(snapshot)
        record = {
            "source": "visible" if visible_only else "upstream",
            "repo": repo,
            "upstream": url,
            "commit": commit,
            "snapshot_commit": str(_git(snapshot, "rev-parse", "HEAD")).strip(),
            "manifest": paths,
            "files": len(actual),
            "upstream_files": files,
            "visible_files": overlaid,
            "stripped": stripped,
        }
        (staging / RECORD).write_text(json.dumps(record, indent=1) + "\n")
        _publish_snapshot(env, staging)
    return Materialized(repo, commit or "visible-only", len(actual), stripped, False, env / "repo")
