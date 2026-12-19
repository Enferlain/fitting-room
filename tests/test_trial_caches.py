import asyncio
import json
import subprocess
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from harbor.environments.podman import PodmanEnvironment
from harbor.models.task.config import EnvironmentConfig
from harbor.models.trial.paths import TrialPaths

from fitting_room.environments import podman
from fitting_room.environments.cache import TrialCaches, cache_mounts
from fitting_room.environments.podman import FrPodmanEnvironment, stale_paths, vendored_setup
from fitting_room.podman_host import BASE_IMAGE, CARGO_HOME, CARGO_TARGET
from fitting_room.store import StoreError


def test_nested_mounts_only_for_existing_packages(tmp_path):
    def mounts():
        return cache_mounts(tmp_path, "repo", {"kind": "pytortch"})

    native = tmp_path / "cubecl_torch/native"
    assert mounts() == {"cargo": CARGO_HOME}
    assert not native.parent.exists()
    (native / "bridge").mkdir(parents=True)
    with pytest.raises(StoreError, match="Missing"):
        mounts()
    (native / "build.sh").touch()
    assert mounts() == {
        "cargo": CARGO_HOME,
        "target": "/work/repo/cubecl_torch/native/target",
        "bridge-target": "/work/repo/cubecl_torch/native/bridge/target",
    }
    (native / "target").mkdir()
    with pytest.raises(StoreError, match="hide"):
        mounts()
    (native / "bridge").rmdir()
    (native / "bridge").symlink_to(tmp_path)
    with pytest.raises(StoreError, match="Unsafe"):
        mounts()


@pytest.mark.parametrize("kind", ["rust", "python+rust"])
def test_warm_mounts_are_private_and_never_copied(tmp_path, kind):
    mounts = cache_mounts(tmp_path, "repo", {"kind": kind})
    assert mounts == {"cargo": CARGO_HOME, "target": CARGO_TARGET}
    for key in mounts:
        (tmp_path / key).mkdir()
    names = set()
    for _ in range(2):
        caches = TrialCaches(tmp_path)
        service = {"volumes": []}
        compose = {"services": {"main": service}}
        checks = caches.configure(compose, tmp_path, mounts)
        assert len(checks) == 2
        for mount in service["volumes"]:
            assert mount["volume"]["nocopy"]
            key = mount["source"]
            spec = compose["volumes"][key]
            assert spec["name"] not in names
            names.add(spec["name"])
            assert spec["driver_opts"] == {
                "device": "overlay",
                "type": "overlay",
                "o": f"lowerdir={tmp_path}/{key},upperdir={caches.root}/{key}-upper,workdir={caches.root}/{key}-work",
            }


def test_reject_unsafe_mount_options_and_symlinked_seeds(tmp_path):
    seed = tmp_path / "seed,other"
    seed.mkdir()
    (seed / "cargo").mkdir()
    caches = TrialCaches(tmp_path)
    with pytest.raises(StoreError, match="Unsafe"):
        caches.configure({}, seed, {"cargo": CARGO_HOME})
    (tmp_path / "cargo").symlink_to(seed / "cargo")
    with pytest.raises(StoreError, match="symlink"):
        caches.configure({}, tmp_path, {"cargo": CARGO_HOME})


def test_busy_volume_preserves_upper(tmp_path, monkeypatch):
    cache = TrialCaches(tmp_path)
    cache.names.append("owned")
    calls = []

    def run(command, **kwargs):
        calls.append(command)
        if "rm" in command:
            raise subprocess.CalledProcessError(2, command)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(StoreError, match="owned"):
        cache.cleanup()
    assert calls[-1] == ["podman", "volume", "rm", "owned"]
    assert cache.root.is_dir()


@pytest.mark.parametrize("failure", ["start", "setup", "cancel"])
def test_cleanup_after_failed_start_and_retry(tmp_path, monkeypatch, failure):
    env = tmp_path / "environment"
    (env / "repo/.git").mkdir(parents=True)
    (tmp_path / "task.toml").write_text('[metadata]\nrepo="fixture"\n')
    for key in ("cargo", "target"):
        (tmp_path / key).mkdir()
    trial = TrialPaths(tmp_path / "trial")
    trial.mkdir()
    bench = {"kind": "rust", "native": str(tmp_path), "rust": "1.99.1"}
    instance = FrPodmanEnvironment(
        env,
        "fixture",
        "session",
        trial,
        EnvironmentConfig(docker_image=BASE_IMAGE),
        repo_environments={"fixture": bench},
    )
    start, stop = AsyncMock(), AsyncMock()
    monkeypatch.setattr(PodmanEnvironment, "start", start)
    monkeypatch.setattr(PodmanEnvironment, "stop", stop)
    cleaned = []
    monkeypatch.setattr(TrialCaches, "cleanup", lambda self: cleaned.append(self.names))
    execute = AsyncMock(return_value=SimpleNamespace(return_code=7, stdout="", stderr="failed"))
    monkeypatch.setattr(instance, "exec", execute)
    if failure == "start":
        start.side_effect = RuntimeError("partial start")
    if failure == "cancel":
        execute.side_effect = asyncio.CancelledError
    with pytest.raises(asyncio.CancelledError if failure == "cancel" else RuntimeError):
        asyncio.run(instance.start(False))
    asyncio.run(instance.stop(False))
    assert stop.await_count == len(cleaned) == 1
    start.side_effect = execute.side_effect = None
    execute.return_value.return_code = 0
    asyncio.run(instance.start(False))
    assert "reflink" not in execute.await_args.args[0]
    assert len(json.loads((trial.trial_dir / "session.compose.json").read_text())["volumes"]) == 2
    asyncio.run(instance.stop(False))
    assert stop.await_count == len(cleaned) == 2
    assert set(cleaned[0]).isdisjoint(cleaned[1])


@pytest.mark.parametrize("has_package", [True, False])
@pytest.mark.parametrize("stale", [[], [b"sources/cubecl/a.rs"]])
def test_native_build_matches_snapshot(tmp_path, monkeypatch, has_package, stale):
    env = tmp_path / "environment"
    (env / "repo/.git").mkdir(parents=True)
    (tmp_path / "task.toml").write_text('[metadata]\nrepo="fixture"\n')
    native = env / "repo/cubecl_torch/native"
    if has_package:
        (native / "bridge").mkdir(parents=True)
        (native / "build.sh").touch()
    for key in ("cargo", "target", "bridge-target"):
        (tmp_path / key).mkdir()
    trial = TrialPaths(tmp_path / "trial")
    trial.mkdir()
    bench = {
        "kind": "pytortch",
        "native": str(tmp_path),
        "rust": "1.99.1",
        "venv": "/store/venv",
        "python": "/store/python/bin/python",
        "commit": "0" * 40,
    }
    monkeypatch.setattr(podman, "stale_paths", lambda snapshot, repo, commit: stale)
    monkeypatch.setattr(podman, "seed_time", lambda repo, commit: 1797369649)
    instance = FrPodmanEnvironment(
        env,
        "fixture",
        "session",
        trial,
        EnvironmentConfig(docker_image=BASE_IMAGE),
        repo_environments={"fixture": bench},
    )
    monkeypatch.setattr(PodmanEnvironment, "start", AsyncMock())
    monkeypatch.setattr(PodmanEnvironment, "stop", AsyncMock())
    monkeypatch.setattr(TrialCaches, "cleanup", lambda self: None)
    execute = AsyncMock(return_value=SimpleNamespace(return_code=0, stdout="", stderr=""))
    monkeypatch.setattr(instance, "exec", execute)
    asyncio.run(instance.start(False))
    command = execute.await_args.args[0]
    assert ("cubecl_torch/native/build.sh" in command) == has_package
    assert command.count("cp -a") == 1
    assert "fr-native-seed" not in command
    assert "isolate_python.py" in command
    volumes = json.loads((trial.trial_dir / "session.compose.json").read_text())["volumes"]
    assert set(volumes) == ({"cargo", "target", "bridge-target"} if has_package else {"cargo"})
    steps = command.split("; ")
    seeded = [i for i, step in enumerate(steps) if step.startswith("[ ! -d sources ]")]
    touched = [
        i for i, s in enumerate(steps) if s.startswith("printf") and s.endswith("touch -c --")
    ]
    restored = [i for i, step in enumerate(steps) if step.endswith("touch -c -d @1797369649 --")]
    if has_package:
        copy = next(i for i, step in enumerate(steps) if step.startswith("cp -a"))
        build = steps.index("cubecl_torch/native/build.sh")
        assert seeded == [copy + 1] and "@1797369649" in steps[copy + 1]
        at = command.index
        build_at = at("cubecl_torch/native/build.sh")
        assert at(podman.STAGE0_TOUCH) < build_at < at(podman.STAGE0_RESTORE)
        if stale:
            assert touched == [copy + 2] and build < restored[0]
            assert "sources/cubecl/a.rs" not in command  # travels packed, never in clear
        else:
            assert not touched and not restored
    else:
        assert not seeded and not touched and not restored
    mounted = json.loads((trial.trial_dir / "session.compose.json").read_text())
    assert all("stale" not in json.dumps(v) for v in mounted["services"]["main"]["volumes"])
    asyncio.run(instance.stop(False))


def _git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def _commit(repo, files):
    repo.mkdir(exist_ok=True)
    _git(repo, "init", "-q")
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text)
    _git(repo, "add", "-A")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "c")


def test_stale_paths_lists_only_differing_vendored_files(tmp_path, monkeypatch):
    seed, snapshot = tmp_path / "seed", tmp_path / "snapshot"
    same = {"sources/cubecl/same.rs": "1", "cubecl_torch/x.py": "seed"}
    _commit(seed, same | {"sources/cubecl/changed.rs": "new", "sources/cubek/gone.rs": "x"})
    _commit(snapshot, same | {"sources/cubecl/changed.rs": "old", "sources/cubek/added.rs": "y"})
    (snapshot / "cubecl_torch/x.py").write_text("ignored: not committed")
    _git(snapshot, "add", "-A")
    _git(snapshot, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "non-vendored")
    monkeypatch.setattr(podman, "repo_path", lambda repo: seed)
    assert stale_paths(snapshot, "fixture", "HEAD") == [
        b"sources/cubecl/changed.rs",
        b"sources/cubek/added.rs",
    ]
    with pytest.raises(StoreError, match="seed commit"):
        stale_paths(snapshot, "fixture", "0" * 40)


def test_vendored_setup_seeds_mtimes_and_rebuilds_only_stale(tmp_path):
    work = tmp_path / "work"
    (work / "sources/a b").mkdir(parents=True)
    for name in ("sources/a b/x.rs", "sources/keep.rs", "other.py"):
        (work / name).write_text("fn main() {}")
        subprocess.run(["touch", "-d", "2026-12-16 14:59", str(work / name)], check=True)
    other = (work / "other.py").stat().st_mtime
    when = 1797369649
    before, after = vendored_setup([b"sources/a b/x.rs"], when)
    for step in before:
        subprocess.run(["bash", "-c", "set -eu; " + step], cwd=work, check=True)
    assert (work / "sources/keep.rs").stat().st_mtime == when
    assert (work / "sources/a b/x.rs").stat().st_mtime > when
    assert (work / "other.py").stat().st_mtime == other
    for step in after:
        subprocess.run(["bash", "-c", "set -eu; " + step], cwd=work, check=True)
    assert (work / "sources/a b/x.rs").stat().st_mtime == when
    assert vendored_setup([], when)[1] == []
