from __future__ import annotations

import base64
from pathlib import Path

from fitting_room.arms import (
    ARM_PLACEMENTS,
    arm_env_vars,
    arm_from_env,
    arm_setup_command,
    inject_arm_into_command,
    load_arm,
)
from fitting_room.config import ConfigRoot, RunConfig
from fitting_room.provenance import build_sidecar
from fitting_room.runner import HOST_LOGIN_VARS, AgentSpec, build_job_config
from fitting_room.toolkits import load_toolkit


def test_stock_arm_is_empty_and_noop(tmp_path: Path) -> None:
    (tmp_path / "arms/stock").mkdir(parents=True)
    arm = load_arm(tmp_path / "arms", "stock")
    assert arm.is_empty
    assert arm_env_vars(arm) == {}
    for harness in ARM_PLACEMENTS:
        assert arm_setup_command(harness, arm) is None
        assert inject_arm_into_command(harness, "run-agent", arm) == "run-agent"


def test_marker_reaches_all_five_harnesses(tmp_path: Path) -> None:
    arm_dir = tmp_path / "arms/marker"
    (arm_dir / "memory").mkdir(parents=True)
    marker = "ARM_MARKER_98765"
    (arm_dir / "system_append.md").write_text(f"Echo {marker}.\n", encoding="utf-8")
    (arm_dir / "instructions.md").write_text("Follow repo rules.\n", encoding="utf-8")
    (arm_dir / "memory/note.md").write_text("Remember X.\n", encoding="utf-8")

    arm = load_arm(tmp_path / "arms", "marker")
    assert not arm.is_empty
    marker_b64 = base64.b64encode(arm.system_append.encode("utf-8")).decode("ascii")

    # Round-trip through env vars
    roundtrip = arm_from_env("marker", arm_env_vars(arm))
    assert roundtrip is not None
    assert roundtrip.system_append == arm.system_append
    assert roundtrip.instructions == arm.instructions
    assert roundtrip.memory == {"note.md": b"Remember X.\n"}

    # Each harness maps to its native surface
    assert "--append-system-prompt" in inject_arm_into_command(
        "omp", "omp --print --mode json -p hi", arm
    )
    assert "developer_instructions" in (arm_setup_command("codex", arm) or "")
    assert "arm_system_append.md" in (arm_setup_command("opencode", arm) or "")
    assert marker_b64 in (arm_setup_command("opencode", arm) or "")
    assert "SOUL.md" in (arm_setup_command("hermes", arm) or "")
    assert "CLAUDE.md" in (arm_setup_command("claude-code", arm) or "")
    assert "AGENTS.md" in (arm_setup_command("codex", arm) or "")

    # Claude Code receives system_append via native append_system_prompt kwarg
    run = RunConfig(
        name="cc-marker",
        harness="claude-code",
        harness_version="2.1.263",
        model="zai/glm-5.3-flash",
        effort="medium",
        arm="marker",
    )
    cfg = build_job_config(
        run,
        [tmp_path],
        1,
        tmp_path,
        AgentSpec(
            import_path="fitting_room.adapters.pinned:FrClaudeCode", kwargs={"version": "2.1.263"}
        ),
        arm=arm,
        podman_options={},
        n_concurrent_trials=1,
    )
    assert cfg["agents"][0]["kwargs"]["append_system_prompt"] == arm.system_append
    assert "FR_ARM_SYSTEM_APPEND" in cfg["agents"][0]["env"]


def test_toolkit_announcement_folds_into_arm_only_when_enabled(tmp_path: Path) -> None:
    (tmp_path / "arms/stock").mkdir(parents=True)
    tk_dir = tmp_path / "toolkits/demo"
    tk_dir.mkdir(parents=True)
    (tk_dir / "toolkit.toml").write_text(
        'announce = true\nannounce_text = "Use bd for tracking."\n',
        encoding="utf-8",
    )
    tk_on = load_toolkit(tmp_path / "toolkits", "demo")
    arm_on = load_arm(tmp_path / "arms", "stock", toolkit=tk_on)
    assert arm_on.announce_applied is True
    assert "Use bd for tracking." in arm_on.system_append

    # Off: no announcement applied
    (tk_dir / "toolkit.toml").write_text(
        'announce = false\nannounce_text = "Use bd for tracking."\n',
        encoding="utf-8",
    )
    tk_off = load_toolkit(tmp_path / "toolkits", "demo")
    arm_off = load_arm(tmp_path / "arms", "stock", toolkit=tk_off)
    assert arm_off.announce_applied is False
    assert arm_off.is_empty

    # Sidecar records placement + announce_applied for non-empty arm
    (tmp_path / "runs").mkdir()
    (tmp_path / "campaigns").mkdir()
    (tmp_path / "serving").mkdir()
    (tk_dir / "toolkit.toml").write_text(
        'announce = true\nannounce_text = "Use bd for tracking."\n',
        encoding="utf-8",
    )
    root = ConfigRoot(tmp_path)
    run = RunConfig(
        name="r1",
        harness="codex",
        harness_version="0.163.0",
        model="local/qwen4",
        effort="medium",
        local_port=8080,
        arm="stock",
        toolkit="demo",
    )
    sidecar = build_sidecar(run, root, tmp_path / "task", "c1")
    assert sidecar["arm"]["announce_applied"] is True
    assert sidecar["arm"]["placement"] == {
        "system_append": "config:$CODEX_HOME/config.toml#developer_instructions"
    }


def test_host_login_vars_blocked() -> None:
    assert "CODEX_AUTH_JSON_PATH" in HOST_LOGIN_VARS
    assert "CODEX_FORCE_AUTH_JSON" in HOST_LOGIN_VARS
