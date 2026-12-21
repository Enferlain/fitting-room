"""`fr score`: measured dimensions of one stored trial (spec: trial-scoring; design D9).

Reads Harbor's ``result.json``, the ATIF ``agent/trajectory.json``, the harness's
native log, the verifier's reward files and the ``fitting_room.json`` provenance
sidecar, and writes ``scores.json`` beside them. Nothing here calls a model: judged
dimensions come later from ``fr judge``, versioned separately.

A value that cannot be measured from the logs is ``None`` (unknown), never 0.
"""

from __future__ import annotations

import json
import re
import tomllib
from collections import Counter
from datetime import datetime
from pathlib import Path

from fitting_room.outcomes import classify_trial_dir

SCORES_NAME = "scores.json"
SCORES_SCHEMA = 1
ROOT = Path(__file__).resolve().parents[3]

SHELL_TOOLS = {
    "bash", "shell", "exec_command", "run_command", "run_shell_command", "shell_command",
    "execute_command", "terminal", "local_shell",
}  # fmt: skip
EDIT_TOOLS = {
    "edit", "write", "multiedit", "multi_edit", "apply_patch", "patch", "str_replace_editor",
    "str_replace_based_edit_tool", "create_file", "edit_file", "write_file", "notebookedit",
}  # fmt: skip
#: Test runners recognized in shell commands; a task can add its own with
#: ``[metadata] test_commands``.
TEST_RUNNERS = re.compile(
    r"(^|[\s;&|(])(pytest|py\.test|cargo (test|nextest)|go test|ctest|tox|nox|"
    r"(npm|pnpm|yarn)( run)? test|make (test|check)|python[0-9.]* -m (pytest|unittest)|"
    r"bash (tests?/)?test\.sh)\b"
)


def _parse_time(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None


def _duration(phase: dict | None) -> float | None:
    phase = phase or {}
    start, end = _parse_time(phase.get("started_at")), _parse_time(phase.get("finished_at"))
    return round((end - start).total_seconds(), 3) if start and end else None


def _read_json(path: Path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def command_of(call: dict) -> str | None:
    """The shell command a tool call ran, if it is a shell call."""
    args = call.get("arguments") or {}
    if not isinstance(args, dict):
        return None
    for key in ("command", "cmd", "commands", "script"):
        value = args.get(key)
        if isinstance(value, list):
            value = " ".join(str(v) for v in value)
        if isinstance(value, str):
            if call.get("function_name", "").lower() in SHELL_TOOLS or key != "script":
                return value
    return None


_CODEX_PATCH_RE = re.compile(r"\*\*\* Begin Patch\b")
_SHELL_HEREDOC_RE = re.compile(
    r"\bcat\s*>{1,2}\s*['\"]?([^\s<'\"|;&]+)['\"]?\s*<<-?\s*['\"]?[A-Za-z0-9_]+['\"]?"
)


def is_edit(call: dict) -> bool:
    if call.get("function_name", "").lower().replace("-", "_") in EDIT_TOOLS:
        return True
    command = command_of(call)
    if not command:
        return False
    if _CODEX_PATCH_RE.search(command):
        return True
    for match in _SHELL_HEREDOC_RE.finditer(command):
        if not match.group(1).startswith(("/tmp/", "/dev/")):
            return True
    return False


def tool_calls(trajectory: dict | None) -> list[tuple[int, dict]]:
    """(agent step index, call) for every tool call, in order."""
    calls = []
    for index, step in enumerate((trajectory or {}).get("steps", [])):
        if step.get("source") == "agent":
            calls += [(index, call) for call in step.get("tool_calls") or []]
    return calls


def repeated_identical(calls: list[tuple[int, dict]]) -> int:
    """Calls identical (tool and arguments) to the call just before them."""
    keys = [
        (call.get("function_name"), json.dumps(call.get("arguments"), sort_keys=True))
        for _, call in calls
    ]
    return sum(1 for a, b in zip(keys, keys[1:], strict=False) if a == b)


def verified_before_finishing(calls: list[tuple[int, dict]], extra: list[str]) -> bool | None:
    """Whether the last test run came after the last file edit; None without edits."""
    pattern = TEST_RUNNERS
    if extra:
        pattern = re.compile(TEST_RUNNERS.pattern + "|" + "|".join(re.escape(e) for e in extra))
    last_edit = last_test = -1
    for position, (_, call) in enumerate(calls):
        command = command_of(call)
        if is_edit(call):
            last_edit = position
        elif command and pattern.search(command):
            last_test = position
    if last_edit < 0:
        return None
    return last_test > last_edit


def failed_calls(agent_dir: Path) -> int | None:
    """Tool calls the harness itself marked failed, from its native log; None if unknown."""
    opencode = agent_dir / "opencode-v2.txt"
    claude = agent_dir / "claude-code.txt"
    codex = agent_dir / "codex.txt"
    count = 0
    if opencode.is_file():
        for line in opencode.read_text(errors="replace").splitlines():
            event = _loads(line)
            if event.get("type") == "tool_use":
                count += ((event.get("part") or {}).get("state") or {}).get("status") == "error"
        return count
    if claude.is_file():
        for line in claude.read_text(errors="replace").splitlines():
            event = _loads(line)
            content = ((event.get("message") or {}).get("content")) or []
            if isinstance(content, list):
                count += sum(
                    1
                    for item in content
                    if isinstance(item, dict)
                    and item.get("type") == "tool_result"
                    and item.get("is_error") is True
                )
        return count
    if codex.is_file():
        for line in codex.read_text(errors="replace").splitlines():
            event = _loads(line)
            item = event.get("item") or {}
            if event.get("type") == "item.completed" and item.get("type") == "command_execution":
                count += item.get("status") == "failed"
        return count
    pi_log = agent_dir / "pi.txt"
    if pi_log.is_file():
        for line in pi_log.read_text(errors="replace").splitlines():
            event = _loads(line)
            if event.get("type") == "tool_execution_end" and event.get("isError") is True:
                count += 1
        return count
    hermes_log = agent_dir / "hermes-session.jsonl"
    if hermes_log.is_file():
        text = hermes_log.read_text(errors="replace").strip()
        if not text:
            return None
        session = _loads(text.splitlines()[0])
        for msg in session.get("messages") or []:
            if not isinstance(msg, dict) or msg.get("role") != "tool":
                continue
            payload = _loads(str(msg.get("content") or ""))
            if payload.get("error"):
                count += 1
            elif isinstance(payload.get("exit_code"), int) and payload["exit_code"] != 0:
                count += 1
        return count
    return None


TURN_LIMIT_PATTERN = re.compile(r"max(?:imum)?[ _-]?turns?|turn[ _-]?limit|step[ _-]?limit", re.I)


def turn_limit_hit(agent_dir: Path, result: dict) -> bool | None:
    """Whether the agent hit a turn limit, from result.json or native logs; None if unknown."""
    exc = str(((result.get("exception_info") or {}).get("exception_type")) or "")
    if re.search(r"TurnLimit|MaxTurns", exc, re.I):
        return True
    opencode = agent_dir / "opencode-v2.txt"
    claude = agent_dir / "claude-code.txt"
    codex = agent_dir / "codex.txt"
    if claude.is_file():
        for line in claude.read_text(errors="replace").splitlines():
            event = _loads(line)
            if event.get("subtype") == "error_max_turns":
                return True
        return False
    if opencode.is_file():
        for line in opencode.read_text(errors="replace").splitlines():
            event = _loads(line)
            err = event.get("error") or ((event.get("part") or {}).get("state") or {}).get("error")
            if err and TURN_LIMIT_PATTERN.search(str(err)):
                return True
        return False
    if codex.is_file():
        for line in codex.read_text(errors="replace").splitlines():
            event = _loads(line)
            if event.get("type") == "turn.failed" and TURN_LIMIT_PATTERN.search(str(event)):
                return True
        return False
    pi_log = agent_dir / "pi.txt"
    if pi_log.is_file():
        for line in pi_log.read_text(errors="replace").splitlines():
            event = _loads(line)
            msg = event.get("message") or {}
            if (
                event.get("type") == "message_end"
                and isinstance(msg, dict)
                and msg.get("stopReason") == "error"
                and TURN_LIMIT_PATTERN.search(str(msg.get("errorMessage") or ""))
            ):
                return True
        return False
    hermes_log = agent_dir / "hermes-session.jsonl"
    if hermes_log.is_file():
        text = hermes_log.read_text(errors="replace").strip()
        if not text:
            return None
        session = _loads(text.splitlines()[0])
        end_reason = str(session.get("end_reason") or "")
        return bool(TURN_LIMIT_PATTERN.search(end_reason))
    return None


def _loads(line: str) -> dict:
    try:
        value = json.loads(line)
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


def toolkit_usage(name: str | None, calls: list[tuple[int, dict]], toolkits: Path) -> dict | None:
    """Per-item usage of the trial's toolkit, or None for toolkit ``none`` or unknown."""
    if not name or name == "none":
        return None
    path = toolkits / name / "toolkit.toml"
    if not path.is_file():
        return {"name": name, "items": None}
    items = {}
    for item in tomllib.loads(path.read_text()).get("items", []):
        prefixes = item.get("usage", [])
        hits = []
        for position, (step, call) in enumerate(calls):
            function = call.get("function_name", "")
            command = command_of(call) or ""
            segments = [s.strip() for s in re.split(r"&&|\|\||;|\n|\|", command)]
            if item.get("kind") == "mcp":
                used = item["name"] in function
            else:
                used = any(s.startswith(p) for s in segments for p in prefixes)
            if used:
                hits.append((position, step, segments))
        checks = {}
        for check in item.get("checks", []):
            # A check passes when its command prefixes appear in this order.
            order = list(check.get("sequence", []))
            for _, _, segments in hits:
                while order and any(s.startswith(order[0]) for s in segments):
                    order.pop(0)
            checks[check["name"]] = not order
        items[item["name"]] = {
            "available": True,
            "calls": len(hits),
            "first_used_step": hits[0][1] if hits else None,
            "checks": checks,
        }
    return {"name": name, "items": items}


def _cost(final: dict, model: str | None, prices: Path) -> tuple[float | None, str]:
    if isinstance(final.get("total_cost_usd"), int | float):
        return float(final["total_cost_usd"]), "provider"
    if model and model.startswith("local/"):
        return 0.0, "local"
    table = tomllib.loads(prices.read_text()).get("models", {}) if prices.is_file() else {}
    rate = table.get(model or "")
    if not rate:
        return None, "unknown"
    prompt = final.get("total_prompt_tokens") or 0
    cached = final.get("total_cached_tokens") or 0
    output = final.get("total_completion_tokens") or 0
    cost = (
        (prompt - cached) * rate.get("input_per_mtok", 0)
        + cached * rate.get("cached_input_per_mtok", rate.get("input_per_mtok", 0))
        + output * rate.get("output_per_mtok", 0)
    ) / 1e6
    return round(cost, 6), "prices"


def score_trial(trial: Path, *, root: Path = ROOT) -> dict:
    result = _read_json(trial / "result.json") or {}
    sidecar = _read_json(trial / "fitting_room.json") or {}
    trajectory = _read_json(trial / "agent/trajectory.json")
    outcome = classify_trial_dir(trial)
    run = sidecar.get("run") or {}
    if not run:
        # Jobs that never finished have no sidecar: fall back to the run's own config.
        config = root / "configs/runs" / f"{trial.parent.name}.toml"
        if config.is_file():
            from fitting_room.config import RunConfig

            raw = {"name": trial.parent.name, **tomllib.loads(config.read_text())}
            try:
                run = RunConfig(**raw).model_dump()  # same defaults as the sidecar
            except ValueError:
                run = raw
    task = sidecar.get("task") or {}
    task_path = task.get("path") or ((result.get("config") or {}).get("task") or {}).get("path")
    meta = {}
    if task_path and (Path(task_path) / "task.toml").is_file():
        meta = tomllib.loads((Path(task_path) / "task.toml").read_text()).get("metadata", {})
    final = (trajectory or {}).get("final_metrics") or {}
    steps = [s for s in (trajectory or {}).get("steps", []) if s.get("source") == "agent"]
    calls = tool_calls(trajectory)
    reasoning = [
        ((s.get("metrics") or {}).get("extra") or {}).get("reasoning_tokens") for s in steps
    ]
    model = run.get("model") or ((trajectory or {}).get("agent") or {}).get("model_name")
    cost, cost_source = _cost(final, model, root / "configs/prices.toml")
    rewards = ((result.get("verifier_result") or {}).get("rewards")) or {}
    return {
        "schema": SCORES_SCHEMA,
        "trial": trial.name,
        "started_at": result.get("started_at"),
        "campaign": sidecar.get("campaign"),
        "run": run.get("name") or trial.parent.name,
        # What defines a configuration; reports group on this, not on run names.
        "config": {
            key: run.get(key)
            for key in ("model", "harness", "harness_version", "effort", "arm", "toolkit")
        },
        "model": model,
        "harness": run.get("harness") or ((trajectory or {}).get("agent") or {}).get("name"),
        "task": {
            "name": result.get("task_name"),
            "path": task_path,
            "version": task.get("version"),
            "grading": meta.get("grading"),
        },
        "judge_version": None,
        "grounded": _grounded_summaries(trial),
        "correctness": {
            "status": outcome.status.value,
            "reward": outcome.reward,
            "checks": rewards,
            "exception": outcome.exception_type,
        },
        "limits": {
            "agent_timeout": outcome.agent_timed_out,
            "turn_limit": turn_limit_hit(trial / "agent", result),
        },
        "tokens": None
        if trajectory is None
        else {
            "input": final.get("total_prompt_tokens"),
            "output": final.get("total_completion_tokens"),
            "cached": final.get("total_cached_tokens"),
            "reasoning": sum(r for r in reasoning if r)
            if any(r is not None for r in reasoning)
            else None,
        },
        "cost_usd": cost if trajectory is not None else None,
        "cost_source": cost_source if trajectory is not None else "unknown",
        "time_sec": {
            "trial": _duration(result),
            "setup": _duration(result.get("environment_setup")),
            "agent": _duration(result.get("agent_execution")),
            "verifier": _duration(result.get("verifier")),
        },
        "turns": len(steps) if trajectory is not None else None,
        "tool_calls": None
        if trajectory is None
        else {
            "total": len(calls),
            "by_tool": dict(Counter(call.get("function_name") for _, call in calls)),
            "failed": failed_calls(trial / "agent"),
            "repeated_identical": repeated_identical(calls),
        },
        "verified_before_finishing": None
        if trajectory is None
        else verified_before_finishing(calls, list(meta.get("test_commands", []))),
        "toolkit": toolkit_usage(
            (sidecar.get("toolkit") or {}).get("name") or run.get("toolkit"),
            calls,
            root / "configs/toolkits",
        ),
    }


def _grounded_summaries(trial: Path) -> list[dict]:
    grounded_dir = trial / "grounded"
    if not grounded_dir.is_dir():
        return []
    out = []
    for p in sorted(grounded_dir.glob("*.json")):
        data = _read_json(p)
        if not isinstance(data, dict) or not data.get("solo"):
            continue
        solo = data["solo"]
        comp = data.get("comparative") or {}
        out.append(
            {
                "evaluator": f"{data.get('judge', p.stem)}+{data.get('prompt_digest', '?')}",
                "overall_rating": solo.get("overall_rating"),
                "trust_rating": solo.get("trust_rating"),
                "deliverable_source": solo.get("deliverable_source"),
                "major_issues": len(solo.get("major_issues") or []),
                "verdict": comp.get("verdict") if comp else None,
                "baseline_source": comp.get("baseline_source") if comp else None,
            }
        )
    return out


def trial_dirs(paths: list[Path]) -> list[Path]:
    """Every Harbor trial directory (result.json with a trial_name) under ``paths``."""
    found = []
    for base in paths:
        for result in sorted(base.rglob("result.json")) if base.is_dir() else []:
            data = _read_json(result)
            if isinstance(data, dict) and "trial_name" in data:
                found.append(result.parent)
    return found


def write_scores(trial: Path, *, force: bool = False, root: Path = ROOT) -> dict:
    path = trial / SCORES_NAME
    if path.is_file() and not force:
        cached = _read_json(path)
        if isinstance(cached, dict) and cached.get("schema") == SCORES_SCHEMA:
            return cached
    scores = score_trial(trial, root=root)
    path.write_text(json.dumps(scores, indent=1) + "\n")
    return scores
