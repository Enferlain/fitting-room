"""Task validation control runner and report writer (external-task-track 5.2, design D5).

Checks a task's declared control expectations in ``[metadata.validation]`` (or defaults:
``noop = 0``, ``oracle = 1``, ``alternative = 1``, ``near-miss = 0``) across:
- ``noop`` (once)
- ``oracle`` (5 times by default)
- any additional variants under ``solution/`` (``alternative``, ``near-miss``, ``pristine``,
  ``historical`` — either ``<variant>.sh`` or ``<variant>/solve.sh``)
- ``tests/upstream-smoke.sh`` (when present)
- ``leaks.probe()`` (leak check for external tasks)

Execution of each control is injected via ``runner`` so unit tests can verify expectation
matching and failure reporting without launching containers.
"""

from __future__ import annotations

import json
import subprocess
import tomllib
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from fitting_room.tasks.leaks import probe as leak_probe

DEFAULT_EXPECTED: dict[str, int | float | dict[str, int | float]] = {
    "noop": 0,
    "oracle": 1,
    "alternative": 1,
    "near-miss": 0,
}

EXTRA_VARIANTS = ("alternative", "near-miss", "pristine", "historical")


@dataclass
class ControlOutcome:
    """Observed outcome for one control run."""

    reward: float | None
    sub_scores: dict[str, float] = field(default_factory=dict)
    detail: str = ""


@dataclass
class ValidationRow:
    control: str
    run: str
    expected: str
    actual: str
    ok: bool
    detail: str = ""


@dataclass
class ValidationReport:
    task_name: str
    rows: list[ValidationRow]

    @property
    def passed(self) -> bool:
        return all(r.ok for r in self.rows)

    def to_markdown(self) -> str:
        lines = [
            f"# Validation report: {self.task_name}",
            "",
            f"Overall: **{'PASS' if self.passed else 'FAIL'}**",
            "",
            "| Control | Run | Expected | Actual | Result | Notes |",
            "|---|---|---|---|---|---|",
        ]
        for r in self.rows:
            status = "PASS" if r.ok else "FAIL"
            notes = r.detail.replace("\n", " ").replace("|", "\\|")
            lines.append(
                f"| `{r.control}` | {r.run} | `{r.expected}` | `{r.actual}` | {status} | {notes} |"
            )
        lines.append("")
        return "\n".join(lines)


#: Executes one control (``noop``, ``oracle``, or a named variant) and returns its outcome.
ControlRunner = Callable[[Path, str], ControlOutcome]


def load_expected_outcomes(task_dir: Path) -> dict[str, int | float | dict[str, int | float]]:
    toml_path = task_dir / "task.toml"
    raw = tomllib.loads(toml_path.read_text(encoding="utf-8")) if toml_path.is_file() else {}
    declared = ((raw.get("metadata") or {}).get("validation")) or {}
    out: dict[str, int | float | dict[str, int | float]] = dict(DEFAULT_EXPECTED)
    for key, value in declared.items():
        if isinstance(value, (int, float, dict)):
            out[str(key)] = value
    return out


def discover_variants(task_dir: Path) -> list[str]:
    """Return available solution control variants present under ``solution/``."""
    sol = task_dir / "solution"
    found: list[str] = []
    if not sol.is_dir():
        return found
    for name in EXTRA_VARIANTS:
        if (sol / f"{name}.sh").is_file() or (sol / name / "solve.sh").is_file():
            found.append(name)
    return found


def _matches(
    expected: int | float | dict[str, int | float], outcome: ControlOutcome
) -> tuple[bool, str, str]:
    if isinstance(expected, dict):
        exp_str = json.dumps(expected, sort_keys=True)
        obs = {k: outcome.sub_scores.get(k) for k in expected}
        act_str = json.dumps(obs, sort_keys=True)
        ok = all(
            obs[k] is not None and abs(float(obs[k]) - float(expected[k])) < 1e-6  # type: ignore[arg-type]
            for k in expected
        )
        return ok, exp_str, act_str
    exp_val = float(expected)
    act_str = "None" if outcome.reward is None else f"{outcome.reward:g}"
    ok = outcome.reward is not None and abs(outcome.reward - exp_val) < 1e-6
    return ok, f"{exp_val:g}", act_str


def _default_smoke_check(task_dir: Path) -> tuple[bool, str]:
    smoke = task_dir / "tests/upstream-smoke.sh"
    if not smoke.is_file():
        return True, "not present (skipped)"
    proc = subprocess.run(
        ["bash", str(smoke)],
        cwd=task_dir,
        capture_output=True,
        text=True,
        timeout=300,
    )
    if proc.returncode == 0:
        return True, "exit 0"
    tail = (proc.stderr or proc.stdout).strip().splitlines()[-1:] or [f"exit {proc.returncode}"]
    return False, tail[0]


def validate_task(
    task_dir: Path,
    *,
    runner: ControlRunner,
    oracle_repeats: int = 5,
    smoke_fn: Callable[[Path], tuple[bool, str]] = _default_smoke_check,
    check_leaks: bool = True,
    report_path: Path | None = None,
) -> ValidationReport:
    """Validate a task against its expected control outcomes and optionally write ``report.md``."""
    toml_path = task_dir / "task.toml"
    raw = tomllib.loads(toml_path.read_text(encoding="utf-8")) if toml_path.is_file() else {}
    task_name = ((raw.get("task") or {}).get("name")) or task_dir.name
    expected_map = load_expected_outcomes(task_dir)

    rows: list[ValidationRow] = []

    # 1. no-op once
    noop_exp = expected_map.get("noop", 0)
    noop_out = runner(task_dir, "noop")
    ok, exp_s, act_s = _matches(noop_exp, noop_out)
    rows.append(ValidationRow("noop", "1/1", exp_s, act_s, ok, noop_out.detail))

    # 2. oracle x oracle_repeats
    oracle_exp = expected_map.get("oracle", 1)
    for idx in range(1, oracle_repeats + 1):
        out = runner(task_dir, "oracle")
        ok, exp_s, act_s = _matches(oracle_exp, out)
        rows.append(
            ValidationRow("oracle", f"{idx}/{oracle_repeats}", exp_s, act_s, ok, out.detail)
        )

    # 3. extra solution variants (alternative, near-miss, pristine, historical)
    for variant in discover_variants(task_dir):
        if variant not in expected_map:
            continue
        out = runner(task_dir, variant)
        ok, exp_s, act_s = _matches(expected_map[variant], out)
        rows.append(ValidationRow(variant, "1/1", exp_s, act_s, ok, out.detail))

    # 4. upstream smoke check (if tests/upstream-smoke.sh exists)
    if (task_dir / "tests/upstream-smoke.sh").is_file():
        s_ok, s_detail = smoke_fn(task_dir)
        rows.append(
            ValidationRow(
                "upstream-smoke", "1/1", "exit 0", "exit 0" if s_ok else "fail", s_ok, s_detail
            )
        )

    # 5. leak probe (when metadata.source == "upstream")
    source = (raw.get("metadata") or {}).get("source")
    if check_leaks and source == "upstream":
        try:
            leak = leak_probe(task_dir)
            detail = (
                f"{len(leak.strings)} strings checked"
                if leak.clean
                else f"names={leak.name_hits} strings={sorted(leak.string_hits)[:5]}"
            )
            rows.append(
                ValidationRow(
                    "leak-probe",
                    "1/1",
                    "clean",
                    "clean" if leak.clean else "leak",
                    leak.clean,
                    detail,
                )
            )
        except Exception as exc:
            rows.append(ValidationRow("leak-probe", "1/1", "clean", "error", False, str(exc)))

    report = ValidationReport(task_name=task_name, rows=rows)
    if report_path is not None:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(report.to_markdown(), encoding="utf-8")
    return report
