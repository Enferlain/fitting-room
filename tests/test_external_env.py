import os
import subprocess
import sys
import sysconfig

import pytest

from fitting_room.bench_env import check_packages, expose_paths, external_inputs
from fitting_room.store import StoreError

HASHED = "langgraph-checkpoint==3.1.0 \\\n    --hash=sha256:" + "a" * 64 + "\n"


def _config(tmp_path, requirements=HASHED, extra='packages = ["langgraph"]\n'):
    configs = tmp_path / "repos"
    (configs / "requirements").mkdir(parents=True)
    (configs / "requirements/langgraph.txt").write_text("# pinned\n" + requirements)
    (configs / "langgraph.toml").write_text(
        '[benchmark]\nkind = "external"\nupstream = "https://example.invalid/langgraph"\n'
        'python = "3.14.10"\nrequirements = "requirements/langgraph.txt"\n'
        'python_paths = ["libs/langgraph", "libs/checkpoint"]\n' + extra
    )
    return configs


def test_external_inputs_pin_hashes_paths_and_packages(tmp_path):
    configs = _config(tmp_path)
    inputs = external_inputs("langgraph", configs)
    assert inputs.python_paths == ("libs/langgraph", "libs/checkpoint")
    assert inputs.packages == ("langgraph",)
    key = inputs.key
    (configs / "requirements/langgraph.txt").write_text(HASHED.replace("3.1.0", "3.1.1"))
    assert external_inputs("langgraph", configs).key != key


@pytest.mark.parametrize(
    ("requirements", "extra", "message"),
    [
        ("langgraph-checkpoint==3.1.0\n", 'packages = ["langgraph"]\n', "without --hash"),
        (HASHED, "", "packages must list"),
        (HASHED, 'packages = ["lang-graph"]\n', "packages must list"),
    ],
)
def test_external_inputs_refuse_unpinned_or_unnamed(tmp_path, requirements, extra, message):
    with pytest.raises(StoreError, match=message):
        external_inputs("langgraph", _config(tmp_path, requirements, extra))


def test_external_inputs_refuse_paths_outside(tmp_path):
    configs = _config(tmp_path)
    text = (configs / "langgraph.toml").read_text()
    (configs / "langgraph.toml").write_text(text.replace('"libs/checkpoint"', '"../escape"'))
    with pytest.raises(StoreError, match="unsafe python_paths"):
        external_inputs("langgraph", configs)
    (configs / "langgraph.toml").write_text(
        text.replace("requirements/langgraph.txt", "../outside.txt")
    )
    with pytest.raises(StoreError, match="requirements must name a file"):
        external_inputs("langgraph", configs)


def test_package_under_test_imports_from_worktree_and_store_copy_is_refused(tmp_path):
    venv = tmp_path / "venv"
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(venv)], check=True)
    worktree = tmp_path / "work/langgraph"
    (worktree / "libs/langgraph/langgraph").mkdir(parents=True)
    (worktree / "libs/langgraph/langgraph/__init__.py").write_text("")
    env = dict(os.environ)
    expose_paths(venv, str(worktree), ("libs/langgraph",), env)
    imported = subprocess.run(
        [str(venv / "bin/python"), "-c", "import langgraph; print(langgraph.__file__)"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()  # fmt: skip
    assert imported.startswith(str(worktree) + "/")
    check_packages(venv, ("langgraph",), str(worktree), env)
    purelib = subprocess.run(
        [str(venv / "bin/python"), "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()  # fmt: skip
    assert purelib != sysconfig.get_path("purelib")
    (venv / purelib / "langgraph").mkdir()
    (venv / purelib / "langgraph/__init__.py").write_text("")
    with pytest.raises(StoreError, match="installed in the store env"):
        check_packages(venv, ("langgraph",), str(worktree), env)


def test_namespace_portion_in_store_env_is_refused(tmp_path):
    venv = tmp_path / "venv"
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(venv)], check=True)
    worktree = tmp_path / "work/langgraph"
    for lib in ("libs/langgraph/langgraph/graph", "libs/checkpoint/langgraph/checkpoint"):
        (worktree / lib).mkdir(parents=True)
        (worktree / lib / "__init__.py").write_text("")
    env = dict(os.environ)
    expose_paths(venv, str(worktree), ("libs/langgraph", "libs/checkpoint"), env)
    check_packages(venv, ("langgraph",), str(worktree), env)
    purelib = subprocess.run(
        [str(venv / "bin/python"), "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()  # fmt: skip
    (venv / purelib / "langgraph/prebuilt").mkdir(parents=True)
    with pytest.raises(StoreError, match="installed in the store env"):
        check_packages(venv, ("langgraph",), str(worktree), env)


def test_toolchains_are_pinned_keyed_and_mounted(tmp_path):
    from fitting_room.environments.podman import FrPodmanOptions, trial_service

    configs = _config(tmp_path)
    plain = external_inputs("langgraph", configs).key
    text = (configs / "langgraph.toml").read_text()
    (configs / "langgraph.toml").write_text(
        text + '[benchmark.toolchains]\ngil = "3.14.10"\nfree = "3.14.10t"\n'
    )
    inputs = external_inputs("langgraph", configs)
    assert inputs.toolchains == (("free", "3.14.10t"), ("gil", "3.14.10"))
    assert inputs.key != plain
    (configs / "langgraph.toml").write_text(text + '[benchmark.toolchains]\ngil = "3.14"\n')
    with pytest.raises(StoreError, match="must pin a CPython patch version"):
        external_inputs("langgraph", configs)
    service, _ = trial_service(
        None, None, {"toolchains": {"gil": str(tmp_path / "py")}}, FrPodmanOptions(), 0
    )
    mount = next(m for m in service["volumes"] if m["target"] == "/toolchain/gil")
    assert mount["source"] == str(tmp_path / "py") and mount["read_only"]


def test_rust_vendor_config_and_trial_mounts(tmp_path):
    from fitting_room.environments.podman import FrPodmanOptions, trial_service
    from fitting_room.podman_host import RUSTUP_HOME

    configs = _config(tmp_path)
    text = (configs / "langgraph.toml").read_text()
    vendor = (
        '[benchmark.vendor]\ncommit = "' + "b" * 40 + '"\nmanifest = "bindings/python/Cargo.toml"\n'
    )
    (configs / "langgraph.toml").write_text(text + vendor)
    with pytest.raises(StoreError, match="needs rust"):
        external_inputs("langgraph", configs)
    plain = external_inputs("langgraph", _config(tmp_path / "plain")).key
    (configs / "langgraph.toml").write_text(
        text.replace("[benchmark]\n", '[benchmark]\nrust = "1.100.0"\n') + vendor
    )
    inputs = external_inputs("langgraph", configs)
    assert inputs.vendor == ("b" * 40, "bindings/python/Cargo.toml") and inputs.key != plain
    bench = {
        "kind": "external",
        "rust": "1.100.0",
        "rustup": str(tmp_path / "rustup"),
        "vendor": str(tmp_path / "vendor"),
    }
    service, _ = trial_service(None, None, bench, FrPodmanOptions(), 0)
    targets = {m["target"]: m for m in service["volumes"]}
    assert targets[RUSTUP_HOME]["read_only"] and targets["/toolchain/vendor"]["read_only"]
    env = service["environment"]
    assert env["PATH"].startswith(f"{RUSTUP_HOME}/toolchains/1.100.0-x86_64-unknown-linux-gnu/bin:")
    assert env["CARGO_HOME"] == "/tmp/fr-cargo-home" and env["CARGO_NET_OFFLINE"] == "true"
