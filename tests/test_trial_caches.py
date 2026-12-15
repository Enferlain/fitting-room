import asyncio
import json
import subprocess
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from harbor.environments.podman import PodmanEnvironment
from harbor.models.task.config import EnvironmentConfig
from harbor.models.trial.paths import TrialPaths

from fitting_room.environments.cache import TrialCaches, cache_mounts
from fitting_room.environments.podman import FrPodmanEnvironment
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
def test_native_build_matches_snapshot(tmp_path, monkeypatch, has_package):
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
    }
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
    asyncio.run(instance.stop(False))
