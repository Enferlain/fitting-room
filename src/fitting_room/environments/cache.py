"""Private, disposable native build caches for rootless Podman trials."""

from __future__ import annotations

import re
import subprocess
import tempfile
from pathlib import Path
from uuid import uuid4

from fitting_room.podman_host import CARGO_HOME, CARGO_TARGET, clean_podman_path, local_podman_env
from fitting_room.store import StoreError


def native_targets(snapshot: Path) -> dict[str, str]:
    """Check the live package before Compose can create nested mount points."""
    package = snapshot / "cubecl_torch"
    if not package.exists() and not package.is_symlink():
        return {}
    native = package / "native"
    build = native / "build.sh"
    for path in (package, native, build, native / "bridge"):
        if path.is_symlink():
            raise StoreError(f"Unsafe native build path: {path}")
    if not build.is_file():
        raise StoreError(f"Missing native build script: {build}")
    script = build.read_text()
    if ".stage0-sources/cubecl" in script and ("rev-parse" in script or "git describe" in script):
        raise StoreError(
            f"{build} requires a pinned .stage0-sources/cubecl Git checkout. "
            "Single-commit snapshots omit nested history. Adapt the task or drop it."
        )
    targets = {"target": "cubecl_torch/native/target"}
    if (native / "bridge").is_dir():
        targets["bridge-target"] = "cubecl_torch/native/bridge/target"
    for relative in targets.values():
        path = snapshot / relative
        if path.exists() or path.is_symlink():
            raise StoreError(f"Refusing to hide snapshot content under a native cache: {path}")
    return targets


def cache_mounts(snapshot: Path, repo: str, benchmark: dict) -> dict[str, str]:
    mounts = {"cargo": CARGO_HOME}
    if benchmark["kind"] == "pytortch":
        for key, relative in native_targets(snapshot).items():
            mounts[key] = f"/work/{repo}/{relative}"
    else:
        mounts["target"] = CARGO_TARGET
    return mounts


def validate_cache_paths(seed: Path, mounts: dict[str, str], parent: Path) -> None:
    for key in mounts:
        lower = seed / key
        if not lower.is_dir() or lower.resolve() != lower:
            raise StoreError(f"Missing or symlinked native cache: {lower}")
        for path in (lower, parent.resolve()):
            if not re.fullmatch(r"[a-zA-Z0-9_./+@-]+", str(path)):
                raise StoreError(f"Unsafe overlay mount option path: {path}")


class TrialCaches:
    """Own only this attempt's volume names and upper/work directories."""

    def __init__(self, parent: Path):
        self.root = Path(tempfile.mkdtemp(prefix=".fr-cache-", dir=parent.resolve()))
        self.names: list[str] = []

    def configure(self, compose: dict, seed: Path, mounts: dict[str, str]) -> list[str]:
        validate_cache_paths(seed, mounts, self.root)
        checks = []
        for key, target in mounts.items():
            lower = seed / key
            upper, work = self.root / f"{key}-upper", self.root / f"{key}-work"
            upper.mkdir()
            work.mkdir()
            name = f"fr-{key}-{uuid4().hex}"
            self.names.append(name)
            compose.setdefault("volumes", {})[key] = {
                "name": name,
                "driver": "local",
                "driver_opts": {
                    "type": "overlay",
                    "device": "overlay",
                    "o": f"lowerdir={lower},upperdir={upper},workdir={work}",
                },
            }
            compose["services"]["main"]["volumes"].append(
                {"type": "volume", "source": key, "target": target, "volume": {"nocopy": True}}
            )
            checks.append(
                f"grep -F ' {target} overlay ' /proc/mounts | cut -d' ' -f4 | "
                f"tr ',' '\\n' | grep -Fx -e 'lowerdir={lower}' -e 'upperdir={upper}' "
                f"-e 'workdir={work}' | wc -l | grep -qx 3 || "
                f"{{ echo 'Expected private overlay at {target}' >&2; exit 1; }}"
            )
        return checks

    def cleanup(self) -> None:
        # Harbor down without --volumes preserves the base image. A failed
        # down must leave any still-mounted uppers intact. Never force removal.
        env = {**local_podman_env(), "PATH": clean_podman_path()}

        def podman(*args: str, check: bool = True, timeout: int = 60) -> int:
            try:
                return subprocess.run(
                    ["podman", *args],
                    env=env,
                    check=check,
                    timeout=timeout,
                    stdout=subprocess.DEVNULL,
                ).returncode
            except (OSError, subprocess.SubprocessError) as error:
                raise StoreError(
                    f"Podman cleanup failed for {' '.join(args)}. Check {self.root}: {error}"
                ) from error

        for name in self.names:
            status = podman("volume", "exists", name, check=False)
            if status == 0:
                podman("volume", "rm", name)
            elif status != 1:
                raise StoreError(f"Cannot check Podman volume {name}, keeping {self.root}")
        # Overlay work dirs can be mode 000 and files may belong to mapped UIDs.
        podman("unshare", "rm", "-rf", "--", str(self.root), timeout=600)
