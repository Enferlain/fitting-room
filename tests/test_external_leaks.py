import json
import subprocess

import pytest

from fitting_room.podman_host import BASE_IMAGE
from fitting_room.tasks.leaks import probe
from fitting_room.tasks.materialize import materialize


def git(path, *args):
    command = ["git", "-C", str(path), "-c", "user.name=t", "-c", "user.email=t@x", *args]
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout


@pytest.fixture
def task(tmp_path, monkeypatch):
    src = tmp_path / "upstream"
    (src / "lib").mkdir(parents=True)
    (src / "lib/graph.py").write_text("def replay_checkpoint(state):\n    return state\n")
    git(src, "init", "-q")
    git(src, "add", "-A")
    git(src, "commit", "-qm", "upstream")
    monkeypatch.setenv("FR_REPOS_DIR", str(tmp_path / "repos"))
    task = tmp_path / "tasks/external/C99-fixture"
    (task / "visible").mkdir(parents=True)
    (task / "task.toml").write_text(
        f'[metadata]\nsource = "upstream"\nrepo = "fixture"\nupstream = "file://{src}"\n'
        f'commit = "{git(src, "rev-parse", "HEAD").strip()}"\n'
        f'[environment]\ndocker_image = "{BASE_IMAGE}"\n'
    )
    (task / "manifest.txt").write_text("lib\n")
    (task / "visible/TASK.md").write_text("Find which checkpoint replays twice.\n")
    (task / "tests").mkdir()
    answer = {
        "function": "replay_checkpoint",
        "culprit": "frobnicated_superstep_7",
        "count": 123457,
    }
    (task / "tests/expected.json").write_text(json.dumps(answer))
    return task


def test_clean_snapshot_passes_and_public_identifiers_are_ignored(task):
    materialize(task, write_digests=True)
    report = probe(task)
    assert report.clean
    assert report.strings == ["123457", "frobnicated_superstep_7"]  # replay_checkpoint is upstream


def test_planted_expected_answer_is_flagged_by_name_and_content(task):
    (task / "visible/notes").mkdir()
    (task / "visible/notes/expected.json").write_text((task / "tests/expected.json").read_text())
    (task / "visible/TASK.md").write_text("Hint: look at frobnicated_superstep_7.\n")
    materialize(task, write_digests=True)
    report = probe(task)
    assert report.name_hits == ["notes/expected.json"]
    assert report.string_hits == {
        "TASK.md": ["frobnicated_superstep_7"],
        "notes/expected.json": ["123457", "frobnicated_superstep_7"],
    }


def test_allowed_strings_are_not_reported(task):
    (task / "visible/answer-format.json").write_text(
        '{"key": "<one of frobnicated_superstep_7, other>"}'
    )
    text = (task / "task.toml").read_text()
    (task / "task.toml").write_text(
        text.replace("[environment]", 'leak_allow = ["frobnicated_superstep_7"]\n[environment]')
    )
    materialize(task, write_digests=True)
    report = probe(task)
    assert report.clean and report.strings == ["123457"]
