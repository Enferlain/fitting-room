import subprocess

import pytest

from fitting_room.podman_host import BASE_IMAGE
from fitting_room.tasks.materialize import MaterializeError, materialize
from fitting_room.tasks.upstream import DIGESTS, snapshot_digests


def git(path, *args):
    command = ["git", "-C", str(path), "-c", "user.name=t", "-c", "user.email=t@x", *args]
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout


@pytest.fixture
def upstream(tmp_path):
    src = tmp_path / "upstream"
    for name, text in {
        "libs/a/x.py": "x = 1\n",
        "libs/a/.env": "SECRET=1\n",
        "libs/b/y.py": "y = 2\n",
        "other/z.py": "z = 3\n",
        "LICENSE": "MIT\n",
    }.items():
        (src / name).parent.mkdir(parents=True, exist_ok=True)
        (src / name).write_text(text)
    git(src, "init", "-q")
    git(src, "add", "-A")
    git(src, "commit", "-qm", "upstream")
    return src, git(src, "rev-parse", "HEAD").strip()


def _task(tmp_path, upstream, commit=None):
    src, head = upstream
    task = tmp_path / "tasks" / "C99-fixture"
    (task / "visible/libs/a").mkdir(parents=True)
    (task / "task.toml").write_text(
        f'[metadata]\nsource = "upstream"\nrepo = "fixture"\nupstream = "file://{src}"\n'
        f'commit = "{commit or head}"\n[environment]\ndocker_image = "{BASE_IMAGE}"\n'
    )
    (task / "manifest.txt").write_text("# upstream paths\nlibs/a\nlibs/b/\nLICENSE\n")
    (task / "visible/TASK.md").write_text("Do the task.\n")
    (task / "visible/libs/a/x.py").write_text("x = 1  # staged edit\n")
    return task


def test_upstream_snapshot_is_manifest_plus_visible_and_reproducible(
    tmp_path, upstream, monkeypatch
):
    monkeypatch.setenv("FR_REPOS_DIR", str(tmp_path / "repos"))
    task = _task(tmp_path, upstream)
    with pytest.raises(MaterializeError, match="--write-digests"):
        materialize(task)
    first = materialize(task, write_digests=True)
    snapshot = task / "environment/repo"
    digests = snapshot_digests(snapshot)
    assert sorted(digests) == ["LICENSE", "TASK.md", "libs/a/x.py", "libs/b/y.py"]
    assert (snapshot / "libs/a/x.py").read_text() == "x = 1  # staged edit\n"
    assert first.stripped == ["libs/a/.env"]
    head = git(snapshot, "rev-parse", "HEAD").strip()
    assert git(snapshot, "rev-list", "--count", "HEAD").strip() == "1"
    assert (tmp_path / "repos/external/fixture/HEAD").is_file()  # bare clone, made on first use
    subprocess.run(["rm", "-rf", str(snapshot)], check=True)
    materialize(task)
    assert snapshot_digests(snapshot) == digests
    assert git(snapshot, "rev-parse", "HEAD").strip() == head


def test_tampered_overlay_and_missing_commit_fail_by_name(tmp_path, upstream, monkeypatch):
    monkeypatch.setenv("FR_REPOS_DIR", str(tmp_path / "repos"))
    task = _task(tmp_path, upstream)
    materialize(task, write_digests=True)
    (task / "visible/TASK.md").write_text("Do the task, but differently.\n")
    with pytest.raises(MaterializeError, match=r"digest differs: TASK\.md"):
        materialize(task)
    (task / "visible/TASK.md").write_text("Do the task.\n")
    (task / "visible/extra.txt").write_text("not recorded\n")
    with pytest.raises(MaterializeError, match=r"unexpected: extra\.txt"):
        materialize(task)
    missing = "0123456789abcdef0123456789abcdef01234567"
    other = _task(tmp_path / "second", upstream, commit=missing)
    (other / DIGESTS).write_text("")
    with pytest.raises(MaterializeError, match=f"fixture has no commit {missing}"):
        materialize(other)


@pytest.mark.parametrize("line", ["../outside", "/etc", "."])
def test_unsafe_manifest_paths_refused(tmp_path, upstream, monkeypatch, line):
    monkeypatch.setenv("FR_REPOS_DIR", str(tmp_path / "repos"))
    task = _task(tmp_path, upstream)
    (task / "manifest.txt").write_text(f"{line}\n")
    with pytest.raises(MaterializeError, match="unsafe path"):
        materialize(task, write_digests=True)


def test_short_commit_and_internal_digest_flag_refused(tmp_path, upstream, monkeypatch):
    monkeypatch.setenv("FR_REPOS_DIR", str(tmp_path / "repos"))
    task = _task(tmp_path, upstream, commit=upstream[1][:12])
    with pytest.raises(MaterializeError, match="full 40-hex commit"):
        materialize(task, write_digests=True)


def test_visible_only_task_has_no_upstream(tmp_path, monkeypatch):
    monkeypatch.setenv("FR_REPOS_DIR", str(tmp_path / "repos"))
    task = tmp_path / "tasks/C98-visible"
    (task / "visible/pkg").mkdir(parents=True)
    (task / "visible/pkg/op.py").write_text("def op(): ...\n")
    (task / "task.toml").write_text(
        f'[metadata]\nsource = "upstream"\nrepo = "custom"\n[environment]\ndocker_image = "{BASE_IMAGE}"\n'
    )
    (task / "manifest.txt").write_text(
        "# no upstream paths: author-written code over pinned libraries\n"
    )
    materialize(task, write_digests=True)
    snapshot = task / "environment/repo"
    assert sorted(snapshot_digests(snapshot)) == ["pkg/op.py"]
    assert '"source": "visible"' in (task / "environment/.materialized.json").read_text()
    (task / "manifest.txt").write_text("lib\n")
    with pytest.raises(MaterializeError, match="no upstream is named"):
        materialize(task)
