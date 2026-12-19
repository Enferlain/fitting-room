"""Provision the single environment selected by each repo's benchmark config."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import tempfile
import tomllib
from dataclasses import dataclass
from pathlib import Path

from fitting_room.store import (
    StoreError,
    building_entry,
    check_uv_filesystem,
    component,
    store_lock,
    uv_cache,
)
from fitting_room.tasks.materialize import (
    REPO_CONFIGS,
    _git,
    repo_path,
    task_source,
)

RECIPE = 1


@dataclass(frozen=True)
class PythonInputs:
    repo: str
    commit: str
    python: str
    sync_args: tuple[str, ...]
    pyproject: str
    lock: str

    @property
    def key(self) -> str:
        payload = [RECIPE, self.python, self.sync_args, self.pyproject, self.lock]
        return hashlib.sha256(json.dumps(payload).encode()).hexdigest()[:20]


def split_env(env: str) -> tuple[str, str | None]:
    """``repo`` or ``repo@variant`` -> (repo, variant or None)."""
    repo, _, variant = env.partition("@")
    if "@" in env and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", variant):
        raise StoreError(f"Invalid benchmark environment variant in {env!r}")
    return repo, variant or None


def benchmark_config(env: str, configs: Path = REPO_CONFIGS) -> dict:
    """The [benchmark] table for ``repo``, or for ``repo@variant`` with that
    ``[benchmark.variants.<variant>]`` table's keys overriding the base."""
    repo, variant = split_env(env)
    config = configs / f"{component(repo)}.toml"
    benchmark = tomllib.loads(config.read_text()).get("benchmark") if config.is_file() else None
    if not isinstance(benchmark, dict) or not benchmark:
        raise StoreError(f"No canonical benchmark environment configured in {config}")
    variants = benchmark.get("variants", {})
    base = {k: v for k, v in benchmark.items() if k != "variants"}
    if variant is None:
        return base
    override = variants.get(variant) if isinstance(variants, dict) else None
    if not isinstance(override, dict) or not override:
        raise StoreError(f"{repo}: no [benchmark.variants.{variant}] in {config}")
    return base | override


def task_env(task: Path) -> str:
    """The environment id a task runs in: its repo, or ``repo@variant`` when
    ``[metadata] benchmark_env`` names a declared variant."""
    meta = tomllib.loads((task / "task.toml").read_text()).get("metadata", {})
    repo, variant = component(meta["repo"]), meta.get("benchmark_env")
    if variant is None:
        return repo
    if not isinstance(variant, str):
        raise StoreError(f"{task}: [metadata] benchmark_env must be a string")
    env = f"{repo}@{variant}"
    split_env(env)
    return env


def benchmark_envs(repo: str, configs: Path = REPO_CONFIGS) -> list[str]:
    """The canonical environment id and every declared variant id for ``repo``."""
    config = configs / f"{component(repo)}.toml"
    benchmark = tomllib.loads(config.read_text()).get("benchmark") or {}
    return [repo, *(f"{repo}@{name}" for name in sorted(benchmark.get("variants", {}) or {}))]


def python_inputs(env: str, configs: Path = REPO_CONFIGS) -> PythonInputs:
    config = benchmark_config(env, configs)
    repo, _ = split_env(env)
    commit, python = config.get("commit"), config.get("python")
    if not isinstance(commit, str) or not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise StoreError(f"{repo}: [benchmark] commit must be a full Git commit ID")
    if not isinstance(python, str) or not re.fullmatch(r"3\.\d+\.\d+t?", python):
        raise StoreError(f"{repo}: [benchmark] python must pin the interpreter patch version")
    src = repo_path(repo)
    return PythonInputs(
        repo,
        commit,
        python,
        tuple(config.get("sync_args", [])),
        str(_git(src, "show", f"{commit}:pyproject.toml")),
        str(_git(src, "show", f"{commit}:uv.lock")),
    )


def _command(args: list[str], env: dict[str, str]) -> str:
    out = subprocess.run(args, env=env, capture_output=True, text=True)
    if out.returncode:
        raise StoreError(f"{' '.join(args[:3])} failed:\n{out.stderr.strip()}")
    return out.stdout.strip()


def _python(version: str, store: Path, env: dict[str, str], offline: bool) -> Path:
    find = ["uv", "python", "find", "--managed-python", "--no-project", version]
    try:
        return Path(_command(find, env)).resolve()
    except StoreError:
        pass
    host_env = dict(env)
    host_env.pop("UV_PYTHON_INSTALL_DIR")
    try:
        cached = Path(_command(find, host_env)).resolve()
    except StoreError:
        if offline:
            raise
    else:
        tree = cached.parent.parent
        dest = store / "python" / tree.name
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
                copy = Path(temp) / tree.name
                shutil.copytree(tree, copy, symlinks=True)
                copy.rename(dest)
        return Path(_command(find, env)).resolve()
    _command(["uv", "python", "install", "--no-bin", version], env)
    return Path(_command(find, env)).resolve()


def managed_python(version: str, store: Path, *, offline: bool) -> Path:
    env = {k: v for k, v in os.environ.items() if not k.startswith("UV_")}
    env["UV_PYTHON_INSTALL_DIR"] = str(store / "python")
    if offline:
        env["UV_OFFLINE"] = "1"
    with store_lock(store / "locks" / "python", exclusive=True):
        return _python(version, store, env, offline)


def _expose_project(venv: Path, repo: str, pyproject: str, env: dict[str, str]) -> None:
    python = venv / "bin/python"
    site = Path(
        _command([str(python), "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"], env)
    )
    worktree = f"/work/{repo}"
    (site / "fitting-room-project.pth").write_text(f"{worktree}/src\n{worktree}\n")
    project = tomllib.loads(pyproject).get("project", {})
    for name, entry in project.get("scripts", {}).items():
        module, function = entry.split(":", 1)
        script = venv / "bin" / component(name)
        payload = (
            "import sys\nfrom importlib import import_module\n"
            "sys.argv.pop(0)\n"
            f"fn = import_module({module!r})\n"
            f"for name in {function.split('.')!r}:\n    fn = getattr(fn, name)\n"
            "sys.exit(fn())\n"
        )
        if script.exists() or script.is_symlink():
            raise StoreError(f"{repo}: project script {name!r} conflicts with a dependency")
        with script.open("x") as stream:
            stream.write(
                f'#!/bin/sh\nexec {shlex.quote(str(python))} -c {shlex.quote(payload)} "$0" "$@"\n'
            )
        script.chmod(0o755)


def ensure_python(inputs: PythonInputs, store: Path, *, offline: bool = False) -> dict:
    cache = uv_cache()
    check_uv_filesystem(store, cache)
    directory = store / "envs" / inputs.repo / inputs.key
    record = directory / "env.json"
    venv = directory / "venv"
    with (
        store_lock(store, exclusive=False),
        store_lock(store / "locks" / inputs.repo / inputs.key, exclusive=True),
    ):
        if record.is_file():
            data = json.loads(record.read_text())
            if (venv / "bin/python").exists() and Path(data["python"]).is_file():
                return data
            raise StoreError(f"Canonical environment is incomplete: {directory}")
        env = {k: v for k, v in os.environ.items() if not k.startswith("UV_")}
        env.update(
            UV_CACHE_DIR=str(cache),
            UV_LINK_MODE="hardlink",
            UV_PYTHON_INSTALL_DIR=str(store / "python"),
            UV_PROJECT_ENVIRONMENT=str(venv),
        )
        if offline:
            env["UV_OFFLINE"] = "1"
        for key in ("VIRTUAL_ENV", "PYTHONPATH", "PYTHONHOME", "CONDA_PREFIX"):
            env.pop(key, None)
        python = managed_python(inputs.python, store, offline=offline)
        with building_entry(directory):
            with tempfile.TemporaryDirectory(dir=store) as tmp:
                project = Path(tmp)
                (project / "pyproject.toml").write_text(inputs.pyproject)
                (project / "uv.lock").write_text(inputs.lock)
                _command(
                    [
                        "uv",
                        "sync",
                        "--project",
                        str(project),
                        "--frozen",
                        "--no-install-project",
                        "--python",
                        str(python),
                        *inputs.sync_args,
                    ],
                    env,
                )
            _expose_project(venv, inputs.repo, inputs.pyproject, env)
            data = {
                "repo": inputs.repo,
                "key": inputs.key,
                "commit": inputs.commit,
                "venv": str(venv),
                "python": str(python),
                "interpreter": _command([str(python), "--version"], env),
                "free_threaded": inputs.python.endswith("t"),
                "lock_sha256": hashlib.sha256(inputs.lock.encode()).hexdigest(),
            }
            (directory / "uv.lock").write_text(inputs.lock)
            pending = record.with_suffix(".tmp")
            pending.write_text(json.dumps(data, indent=2) + "\n")
            pending.rename(record)
        return data


@dataclass(frozen=True)
class ExternalInputs:
    """``kind = "external"``: a venv from hash-pinned requirements, code from the trial.

    The package under test is never installed: a ``.pth`` file puts ``python_paths``
    under the trial's ``/work/<repo>`` on ``sys.path``, so imports resolve to the
    agent's working copy. ``toolchains`` names extra pinned CPython builds that
    trials see read-only at ``/toolchain/<name>`` (for example a GIL and a
    free-threaded build to compile an extension against).
    """

    repo: str
    python: str
    requirements: str
    python_paths: tuple[str, ...]
    packages: tuple[str, ...]
    toolchains: tuple[tuple[str, str], ...] = ()
    rust: str | None = None
    upstream: str | None = None
    vendor: tuple[str, str] | None = None  # (commit, manifest) for `cargo vendor --locked`

    @property
    def key(self) -> str:
        payload = [RECIPE, "external", self.python, self.requirements, self.python_paths]
        if self.toolchains:
            payload.append(self.toolchains)
        if self.rust:
            payload.append([self.rust, self.upstream, self.vendor])
        return hashlib.sha256(json.dumps(payload).encode()).hexdigest()[:20]


def external_inputs(env: str, configs: Path = REPO_CONFIGS) -> ExternalInputs:
    config = benchmark_config(env, configs)
    repo, _ = split_env(env)
    python = config.get("python")
    if not isinstance(python, str) or not re.fullmatch(r"3\.\d+\.\d+t?", python):
        raise StoreError(f"{repo}: [benchmark] python must pin the interpreter patch version")
    name = config.get("requirements")
    path = (configs / name).resolve() if isinstance(name, str) else None
    if path is None or not path.is_relative_to(configs.resolve()) or not path.is_file():
        raise StoreError(f"{repo}: [benchmark] requirements must name a file under {configs}")
    requirements = path.read_text()
    for line in _requirement_lines(requirements):
        if "--hash=" not in line:
            raise StoreError(f"{repo}: requirement without --hash in {name}: {line.split()[0]}")
    paths = config.get("python_paths", ["."])
    for p in paths:
        parts = Path(p).parts
        if not isinstance(p, str) or Path(p).is_absolute() or ".." in parts:
            raise StoreError(f"{repo}: unsafe python_paths entry {p!r}")
    packages = config.get("packages", [])
    if not packages or not all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", p) for p in packages):
        raise StoreError(f"{repo}: [benchmark] packages must list the import names under test")
    toolchains = config.get("toolchains", {})
    for name, version in toolchains.items():
        if not re.fullmatch(r"[a-z][a-z0-9-]*", name) or not re.fullmatch(
            r"3\.\d+\.\d+t?", str(version)
        ):
            raise StoreError(f"{repo}: toolchains entry {name!r} must pin a CPython patch version")
    rust, vendor = config.get("rust"), config.get("vendor")
    if rust is not None and not re.fullmatch(r"\d+\.\d+\.\d+", str(rust)):
        raise StoreError(f"{repo}: [benchmark] rust must pin a toolchain version")
    vendored = None
    if vendor is not None:
        commit, manifest = vendor.get("commit"), vendor.get("manifest")
        if (
            rust is None
            or not config.get("upstream")
            or not isinstance(commit, str)
            or not re.fullmatch(r"[0-9a-f]{40}", commit)
            or not isinstance(manifest, str)
            or Path(manifest).is_absolute()
            or ".." in Path(manifest).parts
        ):
            raise StoreError(
                f"{repo}: [benchmark.vendor] needs rust, upstream, a full commit and a manifest"
            )
        vendored = (commit, manifest)
    return ExternalInputs(
        repo,
        python,
        requirements,
        tuple(paths),
        tuple(packages),
        tuple(sorted(toolchains.items())),
        rust,
        config.get("upstream"),
        vendored,
    )


def _provision_rust(inputs: ExternalInputs, directory: Path) -> None:
    """Install the Rust toolchain into ``directory/rustup`` and, if configured, vendor
    the crates of ``manifest`` at the upstream commit into ``directory/vendor``.

    Runs in the base image, like the native seeds. Trials mount both read-only.
    """
    from fitting_room.podman_host import (
        BASE_IMAGE,
        SYSTEM_PATH,
        clean_podman_path,
        local_podman_env,
    )
    from fitting_room.tasks.upstream import upstream_clone

    for name in ("rustup", "cargo", "vendor"):
        (directory / name).mkdir()
    script = (
        'curl --proto "=https" --tlsv1.2 -fsSL --retry 3 --retry-all-errors '
        "--connect-timeout 20 --max-time 120 https://sh.rustup.rs -o /tmp/rustup.sh\n"
        "sh /tmp/rustup.sh -y --no-modify-path --profile minimal"
        f" --default-toolchain {inputs.rust}\n"
    )
    mounts = [f"{directory / 'rustup'}:/opt/fr-rustup", f"{directory / 'cargo'}:/opt/fr-cargo"]
    with tempfile.TemporaryDirectory(dir=directory.parent) as tmp:
        if inputs.vendor is not None:
            commit, manifest = inputs.vendor
            clone = upstream_clone(inputs.repo, str(inputs.upstream))
            archive = subprocess.run(
                ["git", "-C", str(clone), "archive", "--format=tar", commit],
                capture_output=True,
                check=True,
            ).stdout
            import io
            import tarfile

            with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
                tar.extractall(tmp, filter="data")
            mounts += [f"{tmp}:/src:ro", f"{directory / 'vendor'}:/vendor"]
            script += (
                f"cd /src && cargo vendor --locked --manifest-path {shlex.quote(manifest)}"
                " --versioned-dirs /vendor > /dev/null\n"
            )
        command = ["podman", "run", "--rm", "--pull=never", "--userns=keep-id",
                   "--user", f"{os.getuid()}:{os.getgid()}"]  # fmt: skip
        for mount in mounts:
            command += ["--volume", mount]
        for key, value in {
            "PATH": f"/opt/fr-cargo/bin:{SYSTEM_PATH}",
            "CARGO_HOME": "/opt/fr-cargo",
            "RUSTUP_HOME": "/opt/fr-rustup",
            "RUSTUP_TOOLCHAIN": str(inputs.rust),
        }.items():
            command += ["--env", f"{key}={value}"]
        command += [BASE_IMAGE, "sh", "-ec", script]
        if subprocess.call(command, env={**local_podman_env(), "PATH": clean_podman_path()}):
            raise StoreError(
                f"Could not install Rust {inputs.rust} or vendor crates for {inputs.repo}"
            )
    shutil.rmtree(directory / "cargo")  # downloads and registry cache; vendor/ is what trials use


def _requirement_lines(text: str) -> list[str]:
    """Logical requirement lines (continuations joined), without comments or options."""
    lines, current = [], ""
    for raw in text.splitlines():
        line = raw.split(" #", 1)[0].rstrip()
        if line.lstrip().startswith("#"):
            continue
        current += line[:-1] + " " if line.endswith("\\") else line
        if not line.endswith("\\"):
            if current.strip() and not current.lstrip().startswith("-"):
                lines.append(current.strip())
            current = ""
    return lines


def expose_paths(venv: Path, worktree: str, paths: tuple[str, ...], env: dict[str, str]) -> None:
    python = venv / "bin/python"
    site = Path(
        _command([str(python), "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"], env)
    )
    entries = [str(Path(worktree) / p) if p != "." else worktree for p in paths]
    (site / "fitting-room-project.pth").write_text("".join(e + "\n" for e in entries))


def check_packages(
    venv: Path, packages: tuple[str, ...], worktree: str, env: dict[str, str]
) -> None:
    """Refuse a store venv in which a package under test resolves outside the worktree."""
    script = (
        "import importlib.util, json, sys\n"
        "out = {}\n"
        "for name in sys.argv[1:]:\n"
        "    spec = importlib.util.find_spec(name)\n"
        "    places = []\n"
        "    if spec is not None:\n"
        "        places += [spec.origin] if spec.origin not in (None, 'namespace') else []\n"
        "        places += list(spec.submodule_search_locations or [])\n"
        "    out[name] = places\n"
        "print(json.dumps(out))\n"
    )
    found = json.loads(_command([str(venv / "bin/python"), "-c", script, *packages], env))
    root = worktree.rstrip("/") + "/"
    for name, places in found.items():
        outside = [p for p in places if not str(p).startswith(root)]
        if outside:
            raise StoreError(
                f"package under test {name!r} is installed in the store env: {outside[0]}"
            )


def ensure_external(inputs: ExternalInputs, store: Path, *, offline: bool = False) -> dict:
    cache = uv_cache()
    check_uv_filesystem(store, cache)
    directory = store / "envs" / inputs.repo / inputs.key
    record = directory / "env.json"
    venv = directory / "venv"
    with (
        store_lock(store, exclusive=False),
        store_lock(store / "locks" / inputs.repo / inputs.key, exclusive=True),
    ):
        if record.is_file():
            data = json.loads(record.read_text())
            if (venv / "bin/python").exists() and Path(data["python"]).is_file():
                return data
            raise StoreError(f"Canonical environment is incomplete: {directory}")
        env = {k: v for k, v in os.environ.items() if not k.startswith("UV_")}
        env.update(
            UV_CACHE_DIR=str(cache),
            UV_LINK_MODE="hardlink",
            UV_PYTHON_INSTALL_DIR=str(store / "python"),
        )
        if offline:
            env["UV_OFFLINE"] = "1"
        for key in ("VIRTUAL_ENV", "PYTHONPATH", "PYTHONHOME", "CONDA_PREFIX"):
            env.pop(key, None)
        python = managed_python(inputs.python, store, offline=offline)
        toolchains = {
            name: str(managed_python(version, store, offline=offline).parent.parent)
            for name, version in inputs.toolchains
        }
        worktree = f"/work/{inputs.repo}"
        with building_entry(directory):
            _command(["uv", "venv", "--quiet", "--python", str(python), str(venv)], env)
            with tempfile.TemporaryDirectory(dir=store) as tmp:
                requirements = Path(tmp) / "requirements.txt"
                requirements.write_text(inputs.requirements)
                _command(
                    [
                        "uv", "pip", "install", "--quiet", "--python", str(venv / "bin/python"),
                        "--require-hashes", "--no-deps", "-r", str(requirements),
                    ],
                    env,
                )  # fmt: skip
            check_packages(venv, inputs.packages, worktree, env)
            expose_paths(venv, worktree, inputs.python_paths, env)
            if inputs.rust:
                _provision_rust(inputs, directory)
            data = {
                "repo": inputs.repo,
                "key": inputs.key,
                "kind": "external",
                "venv": str(venv),
                "python": str(python),
                "interpreter": _command([str(python), "--version"], env),
                "free_threaded": inputs.python.endswith("t"),
                "requirements_sha256": hashlib.sha256(inputs.requirements.encode()).hexdigest(),
                "python_paths": list(inputs.python_paths),
                "packages": list(inputs.packages),
                "toolchains": toolchains,
                "rust": inputs.rust,
                "rustup": str(directory / "rustup") if inputs.rust else None,
                "vendor": str(directory / "vendor") if inputs.vendor else None,
            }
            (directory / "requirements.txt").write_text(inputs.requirements)
            pending = record.with_suffix(".tmp")
            pending.write_text(json.dumps(data, indent=2) + "\n")
            pending.rename(record)
        return data


def _versions(lock: str) -> dict[str, set[str]]:
    versions: dict[str, set[str]] = {}
    for package in tomllib.loads(lock).get("package", []):
        versions.setdefault(package["name"], set()).add(package.get("version", "(unversioned)"))
    return versions


def _lock_changes(canonical: str | None, historical: str | None) -> dict:
    current = _versions(canonical) if canonical is not None else {}
    old = _versions(historical) if historical is not None else {}
    status = None
    if historical is not None:
        status = "identical" if historical == canonical else "different"
    return {
        "historical_lock": status,
        "packages": {
            name: {
                "historical": sorted(old.get(name, ())),
                "canonical": sorted(current.get(name, ())),
            }
            for name in sorted(current.keys() | old.keys())
            if old.get(name) != current.get(name)
        },
    }


def _read_lock(src: Path, commit: str, path: str) -> str | None:
    if not _git(src, "--literal-pathspecs", "ls-tree", commit, "--", path):
        return None
    return str(_git(src, "show", f"{commit}:{path}"))


def _python_lock_check(src: Path, commit: str, inputs: PythonInputs) -> dict:
    lock = _read_lock(src, commit, "uv.lock")
    if lock is None:
        return {"key": inputs.key, "historical_lock": None}
    return {
        "key": inputs.key,
        "canonical_python": inputs.python,
        "historical_requires_python": tomllib.loads(lock).get("requires-python"),
        **_lock_changes(inputs.lock, lock),
    }


def _cargo_lock_check(src: Path, canonical: str, historical: str, manifest: str) -> dict:
    path = Path(manifest).with_name("Cargo.lock").as_posix()
    current = _read_lock(src, canonical, path)
    return {
        "path": path,
        "canonical_lock_present": current is not None,
        **_lock_changes(current, _read_lock(src, historical, path)),
    }


def check_task(task: Path, configs: Path = REPO_CONFIGS) -> dict:
    from fitting_room.bench_native import PYTORTCH_MANIFESTS, rust_manifests

    env = task_env(task)
    config = benchmark_config(env, configs)
    if config.get("kind") == "external":
        return {
            "repo": split_env(env)[0],
            "kind": "external",
            "key": external_inputs(env, configs).key,
        }
    repo, commit = task_source(task)
    src = repo_path(repo)
    if not re.fullmatch(r"[a-fA-F0-9]{7,40}", commit):
        raise StoreError(f"{task}: expected a Git commit ID")
    _git(src, "rev-parse", "--verify", f"{commit}^{{commit}}")
    result: dict = {"repo": repo}
    kind = config.get("kind", "python")
    if kind in ("python", "python+rust"):
        result.update(_python_lock_check(src, commit, python_inputs(env, configs)))
    if kind == "python":
        return result
    if kind == "python+rust":
        manifests = rust_manifests(repo, config)
    elif kind == "rust":
        manifests = ("Cargo.toml",)
    elif kind == "pytortch":
        manifests = PYTORTCH_MANIFESTS
    else:
        raise StoreError(f"{repo}: invalid [benchmark] kind {kind!r}")

    canonical = config.get("commit")
    if not isinstance(canonical, str) or not re.fullmatch(r"[a-f0-9]{40}", canonical):
        raise StoreError(f"{repo}: [benchmark] commit must be a full Git commit ID")
    _git(src, "rev-parse", "--verify", f"{canonical}^{{commit}}")
    result["cargo_locks"] = {
        manifest: _cargo_lock_check(src, canonical, commit, manifest) for manifest in manifests
    }
    return result
