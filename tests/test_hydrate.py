import subprocess
from pathlib import Path

import pytest

from fitting_room.tasks.hydrate import HydrateError, hydrate

ROOT = Path(__file__).resolve().parents[1]


def _task(tmp_path, source='"upstream"'):
    task = tmp_path / "tasks/external/C45-langgraph-replay"
    task.mkdir(parents=True)
    (task / "task.toml").write_text(f"[metadata]\nsource = {source}\n")
    return task


def _payload(root):
    (root / "C45/tests").mkdir(parents=True)
    (root / "C45/tests/expected.json").write_text('{"answer": 42}\n')
    (root / "C45/solution").mkdir()
    (root / "C45/solution/solve.sh").write_text("#!/bin/bash\n")


def test_hydrate_copies_payload_and_replaces_stale_copies(tmp_path, monkeypatch):
    private = tmp_path / "private"
    _payload(private)
    monkeypatch.setenv("FR_PRIVATE_DIR", str(private))
    task = _task(tmp_path)
    (task / "tests").mkdir()
    (task / "tests/stale.txt").write_text("old\n")
    assert hydrate(task) == ["tests", "solution"]
    assert (task / "tests/expected.json").read_text() == '{"answer": 42}\n'
    assert not (task / "tests/stale.txt").exists()
    assert (task / "solution/solve.sh").is_file()


def test_hydrate_refuses_internal_tasks_missing_payload_and_symlinks(tmp_path, monkeypatch):
    private = tmp_path / "private"
    monkeypatch.setenv("FR_PRIVATE_DIR", str(private))
    with pytest.raises(HydrateError, match="not an external"):
        hydrate(_task(tmp_path / "a", source='"local"'))
    task = _task(tmp_path / "b")
    with pytest.raises(HydrateError, match="no private payload"):
        hydrate(task)
    _payload(private)
    (private / "C45/tests/link").symlink_to("/etc/hostname")
    with pytest.raises(HydrateError, match="symlink"):
        hydrate(task)
    bad = tmp_path / "c/tasks/external/langgraph"
    bad.mkdir(parents=True)
    (bad / "task.toml").write_text('[metadata]\nsource = "upstream"\n')
    with pytest.raises(HydrateError, match="<id>-<slug>"):
        hydrate(bad)


@pytest.mark.parametrize(
    ("path", "ignored"),
    [
        ("tests/expected.json", True),
        ("solution/solve.sh", True),
        ("environment/.materialized.json", True),
        ("task.toml", False),
        ("instruction.md", False),
        ("manifest.txt", False),
        ("provenance.md", False),
        ("digests.sha256", False),
        ("visible/TASK.md", False),
    ],
)
def test_external_task_private_payload_is_gitignored(path, ignored):
    result = subprocess.run(
        ["git", "-C", str(ROOT), "check-ignore", "-q", f"tasks/external/C45-x/{path}"],
        capture_output=True,
    )
    assert (result.returncode == 0) == ignored
