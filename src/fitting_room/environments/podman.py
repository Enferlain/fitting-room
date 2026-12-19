"""Harbor's rootless Podman backend with benchmark store inputs."""

from __future__ import annotations

import asyncio
import base64
import copy
import gzip
import json
import re
import shlex
import subprocess
import tomllib
from contextlib import nullcontext
from pathlib import Path

from harbor.environments.podman import PodmanEnvironment, PodmanOptions
from harbor.models.task.config import EnvironmentConfig
from harbor.models.trial.paths import TrialPaths
from pydantic import Field

from fitting_room.bench_env import task_env
from fitting_room.environments.cache import TrialCaches, cache_mounts
from fitting_room.podman_host import (
    BASE_IMAGE,
    BASE_IMAGE_NAMES,
    CARGO_HOME,
    CARGO_TARGET,
    NATIVE_DATA_HOME,
    RUSTUP_HOME,
    SYSTEM_PATH,
)
from fitting_room.store import StoreError, component
from fitting_room.tasks.materialize import repo_path, snapshot_lock

IMPORT_PATH = "fitting_room.environments.podman:FrPodmanEnvironment"
SNAPSHOT = "/opt/fr-snapshot"
#: Vendored path dependencies in pytortch snapshots (outside the Cargo workspaces).
VENDORED = b"sources/"
#: The bridge workspace uses the native crate as a path dependency, so the seed keeps
#: the seed commit's build of it in bridge/target (warming cleans only each workspace's
#: own members). Its sources are workspace code that differs between snapshots, and
#: their commit-time mtimes look older than that build. Touch all of the crate's
#: files (uniformly, so nothing is revealed) so Cargo rebuilds it in seconds, and
#: give them back their snapshot mtimes afterwards. Removing the build instead fails
#: on the rootless overlay.
#: Listed from the read-only snapshot, so build outputs written next to the crate
#: (the launcher library) are neither touched nor expected to have a snapshot mtime.
_STAGE0_FILES = (
    f"(cd {SNAPSHOT} && find cubecl_torch/native -path cubecl_torch/native/bridge -prune"
    " -o -type f -print0)"
)
STAGE0_TOUCH = f"{_STAGE0_FILES} | xargs -0 -r touch -c --"
STAGE0_RESTORE = (
    f"{_STAGE0_FILES} | while IFS= read -r -d '' fr_path; do"
    f' touch -c -r "{SNAPSHOT}/$fr_path" -- "$fr_path"; done'
)


def _blobs(repo: Path, rev: str) -> dict[bytes, bytes]:
    listing = subprocess.run(
        ["git", "-C", str(repo), "ls-tree", "-r", "-z", rev],
        capture_output=True,
        check=True,
    ).stdout
    blobs = {}
    for entry in filter(None, listing.split(b"\0")):
        meta, path = entry.split(b"\t", 1)
        blobs[path] = meta.split()[2]
    return blobs


def stale_paths(snapshot: Path, repo: str, seed_commit: str) -> list[bytes]:
    """Vendored snapshot files whose content differs from the seed's commit, or that it lacks.

    Seeds keep vendored path dependencies (sources/cubecl, sources/cubek) built.
    Cargo judges a path dependency fresh by mtime, so it would reuse the seed's
    build of a crate whose source differs unless these files are touched.
    """
    try:
        seed = _blobs(repo_path(repo), seed_commit)
        tree = _blobs(snapshot, "HEAD")
    except subprocess.CalledProcessError as error:
        raise StoreError(f"Cannot compare {snapshot} with seed commit {seed_commit}") from error
    return sorted(
        path for path, blob in tree.items() if path.startswith(VENDORED) and seed.get(path) != blob
    )


def seed_time(repo: str, seed_commit: str) -> int:
    """Commit time of the seed, which `git archive` gave every file it warmed from."""
    try:
        out = subprocess.run(
            ["git", "-C", str(repo_path(repo)), "log", "-1", "--format=%ct", seed_commit],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    except subprocess.CalledProcessError as error:
        raise StoreError(f"Cannot read the time of seed commit {seed_commit}") from error
    return int(out.strip())


def vendored_setup(paths: list[bytes], when: int) -> tuple[list[str], list[str]]:
    """Setup commands around the native build: (before, after).

    Cargo fingerprints a path package whose build script declares no inputs by the
    mtime of its newest file, compared for equality. The seed's files carry the
    seed commit's time, so every vendored file gets that time and matching crates
    stay warm. Files that differ from the seed are touched to now so Cargo rebuilds
    them, then set to the seed time too: the list travels inside the command, not a
    mount, and the tree ends uniform, so the agent cannot see which files change
    later in history (seeds can be newer than the snapshot). A later Cargo run
    rebuilds those crates once more, since their newest-file time changed back.
    """
    before = [f"[ ! -d sources ] || find sources -type f -exec touch -c -d @{when} -- {{}} +"]
    after = []
    if paths:
        packed = base64.b64encode(gzip.compress(b"".join(p + b"\0" for p in paths), mtime=0))
        listing = f"printf %s {packed.decode()} | base64 -d | gzip -dc"
        before.append(f"{listing} | xargs -0 -r touch -c --")
        after.append(f"{listing} | xargs -0 -r touch -c -d @{when} --")
    return before, after


class FrPodmanOptions(PodmanOptions):
    repo_environments: dict[str, dict] = Field(default_factory=dict)
    task_gpu: str | None = None
    harness_path: Path | None = None
    toolkit_path: Path | None = None
    toolkit_beads: bool = False


def task_repo(task: Path) -> str | None:
    meta = tomllib.loads((task / "task.toml").read_text()).get("metadata", {})
    repo = meta.get("repo")
    return component(repo) if repo is not None else None


def validate_gpu(gpus: int, task_gpu: str | None) -> None:
    uuid = r"GPU-[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}"
    if gpus and (gpus != 1 or not re.fullmatch(uuid, task_gpu or "", re.IGNORECASE)):
        raise StoreError("WSL GPU tasks require gpus = 1 and a campaign [gpu] task_gpu UUID")


def trial_service(
    snapshot: Path | None, repo: str | None, benchmark: dict, options: FrPodmanOptions, gpus: int
) -> tuple[dict, list[str]]:
    mounts = []
    variables = {"PATH": SYSTEM_PATH}
    setup = []
    service = {"init": True}

    def bind(source: Path, target: str | None = None) -> None:
        mounts.append(
            {
                "type": "bind",
                "source": str(source),
                "target": target or str(source),
                "read_only": True,
                "bind": {"create_host_path": False},
            }
        )

    def prepend_path(path: Path) -> None:
        variables["PATH"] = f"{path}:{variables['PATH']}"

    if snapshot is not None:
        bind(snapshot, SNAPSHOT)
        service["working_dir"] = f"/work/{repo}"
        setup.append(f"cp -a --no-preserve=ownership {SNAPSHOT}/. .")
    venv_path = benchmark.get("venv")
    if venv_path:
        venv = Path(venv_path)
        python = Path(benchmark["python"])
        bind(venv)
        # The whole interpreter store, not just the resolved install: uv links the venv
        # through its minor-version alias (cpython-3.14-...), which must resolve too.
        bind(python.parent.parent.parent)
        variables.update(
            VIRTUAL_ENV=str(venv),
            UV_PROJECT_ENVIRONMENT=str(venv),
            UV_NO_SYNC="1",
            UV_PYTHON_DOWNLOADS="never",
            UV_PYTHON=str(python),
        )
        prepend_path(venv / "bin")
    for name, tree in (benchmark.get("toolchains") or {}).items():
        # Pinned extra interpreters of an external environment (bench_env.ExternalInputs).
        bind(Path(tree), f"/toolchain/{component(name)}")
    if benchmark.get("kind") == "external" and benchmark.get("rustup"):
        # Read-only toolchain used directly (no rustup proxies), a private writable
        # Cargo home, offline, and the vendored crates the task's .cargo/config.toml names.
        bind(Path(benchmark["rustup"]), RUSTUP_HOME)
        toolchain = f"{RUSTUP_HOME}/toolchains/{benchmark['rust']}-x86_64-unknown-linux-gnu"
        prepend_path(Path(toolchain) / "bin")
        variables.update(
            RUSTUP_HOME=RUSTUP_HOME,
            RUSTUP_TOOLCHAIN=benchmark["rust"],
            CARGO_HOME="/tmp/fr-cargo-home",
            CARGO_NET_OFFLINE="true",
        )
        if benchmark.get("vendor"):
            bind(Path(benchmark["vendor"]), "/toolchain/vendor")
    if native := benchmark.get("native"):
        variables.update(
            CARGO_HOME=CARGO_HOME,
            RUSTUP_HOME=RUSTUP_HOME,
            RUSTUP_TOOLCHAIN=benchmark["rust"],
            CARGO_NET_OFFLINE="true",
        )
        prepend_path(Path(CARGO_HOME) / "bin")
        bind(Path(native) / "rustup", RUSTUP_HOME)
        if benchmark["kind"] == "pytortch":
            if not venv_path:
                raise StoreError("pytortch requires the canonical sd-scripts venv")
            bind(Path(native) / "tracel", f"{NATIVE_DATA_HOME}/tracel")
            variables["XDG_DATA_HOME"] = NATIVE_DATA_HOME
            stage_python = shlex.quote(str(venv / "bin/python"))
            # The repo moved stage0/.venv and stage0/isolate_python.py to .venv and
            # scripts/ on 2026-12-15 (6179d67a); snapshots on either side work.
            setup.append(
                "if [ -f stage0/isolate_python.py ]; then"
                " fr_venv=stage0/.venv fr_isolate=stage0/isolate_python.py;"
                " else fr_venv=.venv fr_isolate=scripts/isolate_python.py; fi; "
                f'uv venv --no-python-downloads --python {stage_python} "$fr_venv"; '
                '"$fr_venv/bin/python" "$fr_isolate" '
                f"{shlex.quote(str(venv))}/lib/python*/site-packages"
            )
        else:
            variables["CARGO_TARGET_DIR"] = CARGO_TARGET
    for install in (options.harness_path, options.toolkit_path):
        if install is not None:
            bind(install)
            prepend_path(install / "bin")
    if options.toolkit_beads and snapshot is not None:
        # The JSONL export is the seed. Dolt writes only to the copied repository.
        setup.append(
            r"""
if [ -f .beads/issues.jsonl ]; then
    issue=$(jq -r 'first(inputs | .id // empty)' -n .beads/issues.jsonl)
    prefix=${issue%-*}
    bd init --from-jsonl --non-interactive --skip-hooks --skip-agents --quiet \
        ${prefix:+--prefix "$prefix"}
fi
""".strip()
        )
    validate_gpu(gpus, options.task_gpu)
    if gpus:
        # The Podman compatibility API treats the short bind form differently
        # on WSL's /usr/lib/wsl mount (the long bind form fails inside crun).
        mounts.append("/usr/lib/wsl:/usr/lib/wsl:ro")
        service["devices"] = ["/dev/dxg"]
        prepend_path(Path("/usr/lib/wsl/lib"))
        variables.update(
            CUDA_VISIBLE_DEVICES=options.task_gpu,
            LD_LIBRARY_PATH="/usr/lib/wsl/lib",
        )
    service.update(volumes=mounts, environment=variables, command=["sleep", "infinity"])
    return service, setup


class FrPodmanEnvironment(PodmanEnvironment):
    options_model = FrPodmanOptions

    def __init__(
        self,
        environment_dir: Path,
        environment_name: str,
        session_id: str,
        trial_paths: TrialPaths,
        task_env_config: EnvironmentConfig,
        *,
        repo_environments: dict[str, dict] | None = None,
        task_gpu: str | None = None,
        harness_path: str | None = None,
        toolkit_path: str | None = None,
        toolkit_beads: bool = False,
        **kwargs,
    ) -> None:
        if task_env_config.docker_image not in BASE_IMAGE_NAMES:
            raise StoreError(f"Fitting-room Podman tasks must use {BASE_IMAGE}")
        task_env_config = task_env_config.model_copy(update={"docker_image": BASE_IMAGE})
        options = FrPodmanOptions(
            repo_environments=repo_environments or {},
            task_gpu=task_gpu,
            harness_path=harness_path,
            toolkit_path=toolkit_path,
            toolkit_beads=toolkit_beads,
        )
        self.harness_path = options.harness_path
        if (environment_dir / "Dockerfile").exists():
            raise StoreError("Remove environment/Dockerfile for a prebuilt Podman task")
        repo = task_repo(environment_dir.parent)
        env = task_env(environment_dir.parent) if repo is not None else None
        self._snapshot_dir = environment_dir if repo is not None else None
        snapshot = None
        if repo is not None:
            snapshot = environment_dir.resolve() / "repo"
            if env not in options.repo_environments:
                raise StoreError(f"Missing canonical environment for {env}")
            task_env_config = task_env_config.model_copy(update={"workdir": f"/work/{repo}"})
        super().__init__(
            environment_dir,
            environment_name,
            session_id,
            trial_paths,
            task_env_config,
            **(kwargs | {"enable_environment_dir_upload": repo is None}),
        )
        service, self._setup = trial_service(
            snapshot,
            repo,
            options.repo_environments.get(env, {}),
            options,
            self._effective_gpus,
        )
        if task_env_config.workdir:
            service["working_dir"] = task_env_config.workdir
        stem = component(session_id)
        # Debian's /etc/profile replaces PATH in login shells (including Codex's
        # exec tool). Restore the trial paths there, too.
        path = service["environment"]["PATH"]
        if path != SYSTEM_PATH:
            profile = trial_paths.trial_dir / f"{stem}.profile.sh"
            profile.write_text(f"export PATH={shlex.quote(path)}\n")
            service["volumes"].append(
                {
                    "type": "bind",
                    "source": str(profile.resolve()),
                    "target": "/etc/profile.d/90-fitting-room-path.sh",
                    "read_only": True,
                    "bind": {"create_host_path": False},
                }
            )
        overlay = trial_paths.trial_dir / f"{stem}.compose.json"
        self._overlay = overlay
        self._service = service
        self._repo = repo
        self._benchmark = options.repo_environments.get(env, {})
        self._caches: TrialCaches | None = None
        self._started_compose = False
        self.extra_docker_compose_paths.append(overlay)

    @property
    def capabilities(self):
        return super().capabilities.model_copy(update={"gpus": True})

    async def start(self, force_build: bool) -> None:
        if force_build:
            raise StoreError("Fitting-room Podman tasks use a prebuilt base image")
        lease = (
            snapshot_lock(self._snapshot_dir, exclusive=False)
            if self._snapshot_dir is not None
            else nullcontext()
        )
        with lease:
            if self._snapshot_dir is not None and not (self._snapshot_dir / "repo/.git").is_dir():
                raise StoreError(f"Run fr task materialize for {self._snapshot_dir.parent}")
            if self._started_compose or self._caches:
                raise StoreError("Retry stop() to finish trial cleanup before restarting")
            try:
                await self._start_trial()
            except BaseException as error:
                try:
                    await self.stop(delete=False)
                except Exception as cleanup:
                    error.add_note(f"Trial cleanup also failed: {cleanup}")
                raise

    async def _start_trial(self) -> None:
        compose = {"services": {"main": copy.deepcopy(self._service)}}
        setup = list(self._setup)
        if seed := self._benchmark.get("native"):
            mounts = cache_mounts(self._snapshot_dir / "repo", self._repo, self._benchmark)
            self._caches = TrialCaches(self._overlay.parent)
            setup[:0] = self._caches.configure(compose, Path(seed), mounts)
            if self._benchmark["kind"] == "pytortch" and "target" in mounts:
                commit = self._benchmark["commit"]
                before, after = vendored_setup(
                    stale_paths(self._snapshot_dir / "repo", self._repo, commit),
                    seed_time(self._repo, commit),
                )
                copied = setup.index(f"cp -a --no-preserve=ownership {SNAPSHOT}/. .")
                setup[copied + 1 : copied + 1] = before
                setup.append(STAGE0_TOUCH)
                setup.append("cubecl_torch/native/build.sh")
                setup.append(STAGE0_RESTORE)
                setup.extend(after)
        self._overlay.write_text(json.dumps(compose, indent=2) + "\n")
        self._started_compose = True
        await super().start(force_build=False)
        if setup:
            result = await self.exec("set -eu; " + "; ".join(setup))
            self.logger.debug("Trial setup output:\n%s%s", result.stdout or "", result.stderr or "")
            if result.return_code:
                command = shlex.join(setup)
                details = result.stderr or result.stdout or f"exit {result.return_code}"
                raise RuntimeError(f"Trial setup failed ({command}): {details}")

    async def stop(self, delete: bool) -> None:
        if self._started_compose:
            await super().stop(delete)
            self._started_compose = False
        if self._caches:
            await asyncio.to_thread(self._caches.cleanup)
            self._caches = None
