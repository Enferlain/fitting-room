"""Harness-neutral arm mapping (design D6; benchmark-foundation 4.5 / 4.6a).

An arm lives under ``configs/arms/<name>/`` with optional:
- ``system_append.md``: appended to the harness's system/developer surface;
- ``instructions.md``: placed in the harness's isolated home instructions file;
- ``memory/``: copied into the harness's isolated home memory directory.

When a toolkit sets ``announce = true`` and provides ``announce_text`` (inline in
``toolkit.toml`` or in ``announce.md`` beside it), that text is appended to
``system_append`` so optional toolkit announcements share the exact same mechanism
and provenance digest.

Only ``stock`` (empty) ships by default; empty arms add no flags or files.
"""

from __future__ import annotations

import base64
import hashlib
import json
import shlex
from dataclasses import dataclass, field
from pathlib import Path

from fitting_room.toolkits import Toolkit

#: Where each harness receives ``system_append.md``, ``instructions.md``, and ``memory/``.
ARM_PLACEMENTS: dict[str, dict[str, str]] = {
    "claude-code": {
        "system_append": "flag:--append-system-prompt",
        "instructions": "home:$CLAUDE_CONFIG_DIR/CLAUDE.md",
        "memory": "home:$CLAUDE_CONFIG_DIR/memory",
    },
    "codex": {
        "system_append": "config:$CODEX_HOME/config.toml#developer_instructions",
        "instructions": "home:$CODEX_HOME/AGENTS.md",
        "memory": "home:$CODEX_HOME/memories",
    },
    "opencode": {
        "system_append": "config:$XDG_CONFIG_HOME/opencode/opencode.json#instructions",
        "instructions": "home:$XDG_CONFIG_HOME/opencode/AGENTS.md",
        "memory": "home:$XDG_CONFIG_HOME/opencode/memory",
    },
    "omp": {
        "system_append": "flag:--append-system-prompt",
        "instructions": "home:$PI_CODING_AGENT_DIR/AGENTS.md",
        "memory": "home:$PI_CODING_AGENT_DIR/memories",
    },
    "hermes": {
        "system_append": "home:$HERMES_HOME/SOUL.md",
        "instructions": "home:$HERMES_HOME/AGENTS.md",
        "memory": "home:$HERMES_HOME/memories",
    },
}


@dataclass(frozen=True)
class Arm:
    name: str
    path: Path
    system_append: str = ""
    instructions: str = ""
    memory: dict[str, bytes] = field(default_factory=dict)
    announce_applied: bool = False

    @property
    def is_empty(self) -> bool:
        return not (self.system_append or self.instructions or self.memory)

    def digest(self) -> str:
        """SHA-256 over resolved arm content (including any applied toolkit announcement)."""
        h = hashlib.sha256()
        h.update(b"system_append\0" + self.system_append.encode("utf-8") + b"\0")
        h.update(b"instructions\0" + self.instructions.encode("utf-8") + b"\0")
        for rel, data in sorted(self.memory.items()):
            h.update(f"memory:{rel}\0".encode() + data + b"\0")
        return "sha256:" + h.hexdigest()

    def placement_for(self, harness: str) -> dict[str, str]:
        """Which native surface each populated piece maps to for ``harness``."""
        table = ARM_PLACEMENTS.get(harness)
        if not table:
            return {}
        out: dict[str, str] = {}
        if self.system_append:
            out["system_append"] = table["system_append"]
        if self.instructions:
            out["instructions"] = table["instructions"]
        if self.memory:
            out["memory"] = table["memory"]
        return out


def _read_optional_text(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip() if path.is_file() else ""


def load_arm(arms_dir: Path, name: str, *, toolkit: Toolkit | None = None) -> Arm:
    """Load ``configs/arms/<name>/`` and optionally fold in a toolkit announcement."""
    path = arms_dir / name
    system_append = _read_optional_text(path / "system_append.md")
    instructions = _read_optional_text(path / "instructions.md")
    memory: dict[str, bytes] = {}
    mem_dir = path / "memory"
    if mem_dir.is_dir():
        for f in sorted(mem_dir.rglob("*")):
            if f.is_file() and f.name != ".gitkeep":
                memory[f.relative_to(mem_dir).as_posix()] = f.read_bytes()

    announce_applied = False
    if toolkit is not None and toolkit.announce and toolkit.announce_text.strip():
        parts = [p for p in (system_append, toolkit.announce_text.strip()) if p]
        system_append = "\n\n".join(parts)
        announce_applied = True

    return Arm(
        name=name,
        path=path,
        system_append=system_append,
        instructions=instructions,
        memory=memory,
        announce_applied=announce_applied,
    )


def _write_b64_cmd(dest_expr: str, data: bytes) -> str:
    encoded = base64.b64encode(data).decode("ascii")
    return (
        f'mkdir -p "$(dirname {dest_expr})" && '
        f"printf '%s' {shlex.quote(encoded)} | base64 -d > {dest_expr}"
    )


def arm_setup_command(harness: str, arm: Arm) -> str | None:
    """Return a POSIX shell snippet staging arm files inside the harness's isolated home.

    Returns ``None`` when the arm requires no staged home-dir files.
    """
    if arm.is_empty:
        return None
    table = ARM_PLACEMENTS.get(harness)
    if not table:
        return None
    cmds: list[str] = []

    home_roots = {
        "claude-code": '"${CLAUDE_CONFIG_DIR:-$HOME/.claude}"',
        "codex": '"${CODEX_HOME:-/installed-agent/codex-home}"',
        "opencode": '"${XDG_CONFIG_HOME:-$HOME/.config}/opencode"',
        "omp": '"${PI_CODING_AGENT_DIR:-$HOME/.omp/agent}"',
        "hermes": '"${HERMES_HOME:-/tmp/hermes}"',
    }
    home = home_roots[harness]

    if arm.instructions:
        fname = "CLAUDE.md" if harness == "claude-code" else "AGENTS.md"
        cmds.append(
            _write_b64_cmd(f'"{home.strip(chr(34))}/{fname}"', arm.instructions.encode("utf-8"))
        )

    if arm.memory:
        mem_sub = "memory" if harness in ("claude-code", "opencode") else "memories"
        for rel, data in sorted(arm.memory.items()):
            cmds.append(_write_b64_cmd(f'"{home.strip(chr(34))}/{mem_sub}/{rel}"', data))

    if arm.system_append:
        if harness == "hermes":
            cmds.append(
                _write_b64_cmd(
                    f'"{home.strip(chr(34))}/SOUL.md"', arm.system_append.encode("utf-8")
                )
            )
        elif harness == "codex":
            # Prepend developer_instructions at the top of $CODEX_HOME/config.toml so it
            # stays a top-level TOML key (before any [table] header). `grep -v` returns 1
            # when no lines remain, so guard it with `|| true`.
            cfg_path = f'"{home.strip(chr(34))}/config.toml"'
            line = f"developer_instructions = {json.dumps(arm.system_append)}\n"
            cmds.append(
                f"mkdir -p {home} && "
                f"{{ printf '%s' {shlex.quote(line)}; "
                f"if [ -f {cfg_path} ]; then "
                f'grep -v "^developer_instructions =" {cfg_path} || true; fi; }} '
                f"> {cfg_path}.tmp && mv {cfg_path}.tmp {cfg_path}"
            )
        elif harness == "opencode":
            append_path = f'"{home.strip(chr(34))}/arm_system_append.md"'
            cmds.append(_write_b64_cmd(append_path, arm.system_append.encode("utf-8")))

    return " && ".join(cmds) if cmds else None


def arm_env_vars(arm: Arm) -> dict[str, str]:
    """Encode non-empty arm payloads for adapters to consume cleanly without touching Harbor."""
    if arm.is_empty:
        return {}
    env: dict[str, str] = {}
    if arm.system_append:
        env["FR_ARM_SYSTEM_APPEND"] = arm.system_append
    if arm.instructions:
        env["FR_ARM_INSTRUCTIONS"] = arm.instructions
    if arm.memory:
        env["FR_ARM_MEMORY_B64_JSON"] = base64.b64encode(
            json.dumps(
                {k: base64.b64encode(v).decode("ascii") for k, v in sorted(arm.memory.items())}
            ).encode()
        ).decode("ascii")
    return env


def arm_from_env(name: str, env: dict[str, str] | None) -> Arm | None:
    """Reconstruct an :class:`Arm` from ``FR_ARM_*`` environment entries."""
    if not env:
        return None
    sa = env.get("FR_ARM_SYSTEM_APPEND", "")
    instr = env.get("FR_ARM_INSTRUCTIONS", "")
    mem_raw = env.get("FR_ARM_MEMORY_B64_JSON", "")
    memory: dict[str, bytes] = {}
    if mem_raw:
        decoded = json.loads(base64.b64decode(mem_raw).decode("utf-8"))
        memory = {k: base64.b64decode(v) for k, v in decoded.items()}
    if not (sa or instr or memory):
        return None
    return Arm(name=name, path=Path("."), system_append=sa, instructions=instr, memory=memory)


def inject_arm_into_command(harness: str, command: str, arm: Arm | None) -> str:
    """Prepend arm staging commands and inject CLI system-append flags where applicable."""
    if arm is None or arm.is_empty:
        return command
    if harness == "codex" and "codex exec" not in command:
        return command
    if harness == "omp" and arm.system_append and "omp --print --mode json " in command:
        command = command.replace(
            "omp --print --mode json ",
            f"omp --print --mode json --append-system-prompt {shlex.quote(arm.system_append)} ",
            1,
        )
    setup = arm_setup_command(harness, arm)
    if setup:
        return f"({setup}) && {command}"
    return command
