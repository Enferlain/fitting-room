import json
import subprocess

import pytest
from typer.testing import CliRunner

from fitting_room.bench_env import check_task, python_inputs
from fitting_room.cli import app
from fitting_room.config import ConfigRoot
from fitting_room.harness_store import RECIPES
from fitting_room.store import StoreError, check_uv_filesystem, store_path
from fitting_room.store_gc import collect_store
from fitting_room.toolkits import load_toolkit


@pytest.fixture
def benchmark(tmp_path, monkeypatch):
    repo = tmp_path / "sources" / "example"
    repo.mkdir(parents=True)
    config = tmp_path / "configs" / "repos"
    config.mkdir(parents=True)
    monkeypatch.setenv("FR_REPOS_DIR", str(repo.parent))

    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()

    git("init", "-q")
    (repo / "pyproject.toml").write_text('[project]\nname = "example"\nversion = "1"\n')
    (repo / "native").mkdir()
    (repo / "cubecl_torch/native/bridge").mkdir(parents=True)

    def commit(version):
        (repo / "uv.lock").write_text(
            f'requires-python = ">=3.12"\n[[package]]\nname = "p"\nversion = "{version}"\n'
        )
        (repo / "Cargo.lock").write_text(f'[[package]]\nname = "crate"\nversion = "{version}"\n')
        (repo / "cubecl_torch/native/Cargo.lock").write_text(
            f'[[package]]\nname = "cube"\nversion = "{version}"\n'
        )
        bridge = repo / "cubecl_torch/native/bridge/Cargo.lock"
        if version == "2":
            (repo / "native/Cargo.lock").write_text('[[package]]\nname = "new"\nversion = "2"\n')
            bridge.unlink()
        else:
            bridge.write_text('[[package]]\nname = "bridge"\nversion = "1"\n')
        git("add", ".")
        git("-c", "user.name=test", "-c", "user.email=test@example.com", "commit", "-qm", version)
        return git("rev-parse", "HEAD")

    historical = commit("1")
    canonical = commit("2")
    (config / "example.toml").write_text(
        f'[benchmark]\ncommit = "{canonical}"\npython = "3.14.5t"\n'
    )
    return config, historical, canonical


def test_historical_lock_and_old_env_selector_are_diagnostic_only(tmp_path, benchmark):
    configs, history, canonical = benchmark
    task = tmp_path / "task"
    task.mkdir()
    store = tmp_path / "store"
    task_toml = task / "task.toml"
    task_toml.write_text(
        f'[metadata]\nrepo = "example"\nstart_commit = "{history}"\nenv = "lock"\n'
    )
    result = check_task(task, configs)
    assert result["historical_lock"] == "different"
    assert result["packages"] == {"p": {"historical": ["1"], "canonical": ["2"]}}
    assert result["key"] == python_inputs("example", configs).key
    task_toml.write_text(f'[metadata]\nrepo = "example"\nstart_commit = "{canonical}"\n')
    identical = check_task(task, configs)
    assert identical["historical_lock"] == "identical" and identical["key"] == result["key"]
    assert not store.exists()


@pytest.mark.parametrize("kind", ["rust", "python+rust"])
def test_env_check_reports_historical_cargo_versions(tmp_path, benchmark, kind):
    configs, history, canonical = benchmark
    task = tmp_path / "task"
    task.mkdir()
    (task / "task.toml").write_text(
        f'[metadata]\nrepo = "example"\nstart_commit = "{history}"\n'
    )
    (configs / "example.toml").write_text(
        f'[benchmark]\nkind = "{kind}"\ncommit = "{canonical}"\npython = "3.14.5t"\n'
        'rust = "1.99.1"\nrust_manifests = ["Cargo.toml", "native/Cargo.toml"]\n'
    )
    result = check_task(task, configs)
    assert result["cargo_locks"]["Cargo.toml"] == {
        "path": "Cargo.lock",
        "canonical_lock_present": True,
        "historical_lock": "different",
        "packages": {"crate": {"historical": ["1"], "canonical": ["2"]}},
    }
    if kind == "python+rust":
        assert result["cargo_locks"]["native/Cargo.toml"] == {
            "path": "native/Cargo.lock",
            "canonical_lock_present": True,
            "historical_lock": None,
            "packages": {"new": {"historical": [], "canonical": ["2"]}},
        }
        assert result["packages"] == {"p": {"historical": ["1"], "canonical": ["2"]}}
    else:
        assert "packages" not in result


def test_env_check_pytortch_reports_both_locks_without_python_checkout(tmp_path, benchmark):
    configs, history, canonical = benchmark
    (tmp_path / "task.toml").write_text(
        f'[metadata]\nrepo = "example"\nstart_commit = "{history}"\n'
    )
    (configs / "example.toml").write_text(f'[benchmark]\nkind = "pytortch"\ncommit = "{canonical}"\n')
    locks = check_task(tmp_path, configs)["cargo_locks"]
    native = locks["cubecl_torch/native/Cargo.toml"]
    assert native["canonical_lock_present"]
    assert native["packages"] == {"cube": {"historical": ["1"], "canonical": ["2"]}}
    bridge = locks["cubecl_torch/native/bridge/Cargo.toml"]
    assert not bridge["canonical_lock_present"]
    assert bridge["packages"] == {"bridge": {"historical": ["1"], "canonical": []}}


def test_store_rejects_windows_paths_and_symlinks(tmp_path, monkeypatch):
    shortcut = tmp_path / "shortcut"
    shortcut.symlink_to("/mnt/c/benchmark")
    monkeypatch.setenv("FR_STORE", str(shortcut))
    with pytest.raises(StoreError, match="WSL filesystem"):
        store_path()
    result = CliRunner().invoke(app, ["doctor"])
    assert result.exit_code == 2
    assert "/mnt/c/benchmark" in result.output


def test_store_and_uv_cache_must_share_filesystem(tmp_path, monkeypatch):
    def device(path):
        return 1 if path.name == "store" else 2

    monkeypatch.setattr("fitting_room.store._device", device)
    with pytest.raises(StoreError, match="share a filesystem"):
        check_uv_filesystem(tmp_path / "store", tmp_path / "cache")


def test_gc_only_applies_to_stale_managed_entries(tmp_path, benchmark):
    configs, _, _ = benchmark
    root = ConfigRoot(configs.parent)
    root.runs.mkdir()
    (root.arms / "stock").mkdir(parents=True)
    (root.toolkits / "none").mkdir(parents=True)
    (root.runs / "run.toml").write_text(
        'harness = "omp"\nharness_version = "1"\nmodel = "zai/model"\neffort = "high"\n'
    )
    store = tmp_path / "store"
    active = store / "envs/example" / python_inputs("example", configs).key
    old = store / "envs/example" / ("0" * 20)
    referenced = store / "harness/omp/1"
    old_pin = store / "harness/omp/2"
    foreign = store / "envs/other" / ("1" * 20)
    for path in (active, old, referenced, old_pin, foreign):
        path.mkdir(parents=True)
        (path / "env.json").write_text(json.dumps({"key": path.name}))
    for path in (referenced, old_pin):
        (path / "harness.json").write_text(
            json.dumps({"harness": "omp", "version": path.name, "recipe": RECIPES["omp"]})
        )
    unmanaged = store / "harness/omp/3"
    unmanaged.mkdir()
    with pytest.raises(StoreError, match="Found no run configs"):
        collect_store(store, ConfigRoot(tmp_path / "wrong-configs"), apply=True)
    assert collect_store(store, root) == [old, old_pin]
    assert old.exists() and old_pin.exists()
    assert collect_store(store, root, apply=True) == [old, old_pin]
    assert all(path.exists() for path in (active, referenced, foreign, unmanaged))
    assert all(not path.exists() for path in (old, old_pin))


def test_gc_preserves_referenced_toolkit_digest(tmp_path):
    root = ConfigRoot(tmp_path / "configs")
    root.runs.mkdir(parents=True)
    (root.arms / "stock").mkdir(parents=True)
    config = root.toolkits / "dev-stack"
    config.mkdir(parents=True)
    (config / "toolkit.toml").write_text('[store]\nbd = "1.3.2"\n')
    (root.runs / "run.toml").write_text('harness = "oracle"\ntoolkit = "dev-stack"\n')
    store = tmp_path / "store"
    tree = store / "toolkits/dev-stack"
    current = tree / load_toolkit(root.toolkits, "dev-stack").store_digest()
    old = tree / ("0" * 64)
    unmanaged = tree / ("1" * 64)
    for entry in (current, old, unmanaged):
        entry.mkdir(parents=True)
    for entry in (current, old):
        (entry / "toolkit.digest").write_text(entry.name)

    (config / "README.md").write_text("Documentation is not an installation input.")
    assert collect_store(store, root) == [old]
    assert old.is_dir()
    assert collect_store(store, root, apply=True) == [old]
    assert current.is_dir() and unmanaged.is_dir() and not old.exists()


def test_failed_store_cleanup_keeps_the_provisioning_error(tmp_path, monkeypatch):
    from fitting_room.store import building_entry

    def cannot_clean(path):
        raise PermissionError(f"cannot delete {path.name}")

    monkeypatch.setattr("fitting_room.store.shutil.rmtree", cannot_clean)
    with pytest.raises(StoreError, match=r"uv build failed\nCleanup .*also failed: cannot delete"):
        with building_entry(tmp_path / "entry"):
            raise StoreError("uv build failed")


def test_native_archive_reports_the_missing_git_commit(tmp_path, benchmark):
    from fitting_room.bench_native import _archive

    configs, _, _ = benchmark
    missing = "0" * 40
    with pytest.raises(StoreError, match=rf"example@{missing}: .+{missing}"):
        _archive("example", missing, tmp_path / "archive", configs)


def test_composite_python_rust_env_keeps_both_halves_in_gc(tmp_path, benchmark):
    from fitting_room.bench_native import native_key, rust_manifests

    configs, _, canonical = benchmark
    manifest = "crates/native/Cargo.toml"
    (configs / "example.toml").write_text(
        f'[benchmark]\nkind = "python+rust"\ncommit = "{canonical}"\npython = "3.14.5t"\n'
        f'rust = "1.99.1"\nrust_manifests = ["{manifest}"]\n'
    )
    config = {"kind": "python+rust", "commit": canonical, "rust": "1.99.1"}
    with pytest.raises(StoreError, match="rust_manifests"):
        native_key("example", config, configs)
    for bad in (["/abs/Cargo.toml"], ["../x/Cargo.toml"], ["a/b.toml"], []):
        with pytest.raises(StoreError):
            rust_manifests("example", {"rust_manifests": bad})
    config["rust_manifests"] = [manifest]
    native = native_key("example", config, configs)
    assert native != native_key("example", config | {"rust_manifests": ["x/Cargo.toml"]}, configs)
    root = ConfigRoot(configs.parent)
    root.runs.mkdir()
    store = tmp_path / "store"
    keep = [
        store / "envs/example" / python_inputs("example", configs).key,
        store / "envs/example" / native,
    ]
    old = store / "envs/example" / ("0" * 20)
    for path in (*keep, old):
        path.mkdir(parents=True)
        (path / "env.json").write_text("{}")
    assert collect_store(store, root, apply=True) == [old]
    assert all(path.exists() for path in keep)


def test_composite_trial_gets_venv_and_rust_target():
    from fitting_room.environments.podman import FrPodmanOptions, trial_service

    record = {
        "venv": "/store/envs/sd/py/venv",
        "python": "/store/python/cpython-3.14.5t/bin/python3.14t",
        "kind": "python+rust",
        "rust": "1.99.1",
        "native": "/store/envs/sd/native",
    }
    service, setup = trial_service(None, None, record, FrPodmanOptions(), 0)
    env = service["environment"]
    assert env["VIRTUAL_ENV"] == record["venv"] and env["CARGO_TARGET_DIR"] == "/opt/fr-target"
    assert env["RUSTUP_TOOLCHAIN"] == "1.99.1" and env["CARGO_NET_OFFLINE"] == "true"
    assert not setup  # Native overlays are attached under the snapshot lock at start.


def test_gc_collects_referenced_harness_built_with_old_recipe(tmp_path, monkeypatch):
    root = ConfigRoot(tmp_path / "configs")
    root.runs.mkdir(parents=True)
    (root.arms / "stock").mkdir(parents=True)
    (root.toolkits / "none").mkdir(parents=True)
    (root.runs / "run.toml").write_text(
        'harness = "omp"\nharness_version = "1.0.0"\nmodel = "zai/model"\neffort = "high"\n'
    )
    store = tmp_path / "store"
    path = store / "harness/omp/1.0.0"
    path.mkdir(parents=True)
    (path / "harness.json").write_text(
        json.dumps({"harness": "omp", "version": "1.0.0", "recipe": RECIPES["omp"]})
    )
    assert collect_store(store, root) == []
    monkeypatch.setitem(RECIPES, "omp", RECIPES["omp"] + 1)
    assert collect_store(store, root) == [path]


def test_toolkit_recipe_is_part_of_the_digest(tmp_path, monkeypatch):
    from fitting_room import toolkits

    config = tmp_path / "dev-stack"
    config.mkdir()
    (config / "toolkit.toml").write_text('[store]\nbd = "1.3.2"\n')
    before = toolkits.load_toolkit(tmp_path, "dev-stack").store_digest()
    monkeypatch.setattr(toolkits, "TOOLKIT_RECIPE", toolkits.TOOLKIT_RECIPE + 1)
    assert toolkits.load_toolkit(tmp_path, "dev-stack").store_digest() != before
