"""`fr task hydrate`: restore an external task's private payload (design D1).

External tasks track only their shell (task.toml, instruction.md, manifest.txt,
provenance.md, digests.sha256, visible/). Their ``tests/`` and ``solution/`` hold
oracles and expected answers, which must never reach the public remote, so they
live in ``work/domain-tasks/private/<id>/`` and are copied into the task here.
``<id>`` is the task directory's prefix (``C45`` for ``C45-langgraph-replay``).
"""

from __future__ import annotations

import os
import re
import shutil
import tomllib
from pathlib import Path

PRIVATE_DIR_ENV = "FR_PRIVATE_DIR"
DEFAULT_PRIVATE_DIR = Path(__file__).resolve().parents[3] / "work/domain-tasks/private"
PAYLOAD = ("tests", "solution")


class HydrateError(Exception):
    pass


def private_root() -> Path:
    return Path(os.environ.get(PRIVATE_DIR_ENV) or DEFAULT_PRIVATE_DIR).expanduser()


def task_id(task_dir: Path) -> str:
    match = re.match(r"([A-Za-z]+[0-9]+)-", task_dir.resolve().name)
    if not match:
        raise HydrateError(f"{task_dir.name}: expected an '<id>-<slug>' directory name")
    return match.group(1)


def hydrate(task_dir: Path) -> list[str]:
    """Copy ``tests/`` and ``solution/`` from the private payload; return what was copied."""
    config = task_dir / "task.toml"
    meta = tomllib.loads(config.read_text()).get("metadata", {}) if config.is_file() else {}
    if meta.get("source") != "upstream":
        raise HydrateError(f"{task_dir} is not an external (source = \"upstream\") task")
    source = private_root() / task_id(task_dir)
    found = [name for name in PAYLOAD if (source / name).is_dir()]
    if "tests" not in found:
        raise HydrateError(f"no private payload at {source}/tests")
    for name in found:
        for path in (source / name).rglob("*"):
            if path.is_symlink():
                raise HydrateError(f"{path} is a symlink; the payload must be plain files")
        dest = task_dir / name
        if dest.is_symlink() or dest.is_file():
            dest.unlink()
        elif dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(source / name, dest)
    return found
