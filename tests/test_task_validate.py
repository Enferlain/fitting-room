from __future__ import annotations

from pathlib import Path

from fitting_room.tasks.validate import ControlOutcome, validate_task


def _make_toy_external_task(root: Path, validation_toml: str) -> Path:
    tdir = root / "tasks/external/C99-toy"
    (tdir / "solution").mkdir(parents=True)
    (tdir / "tests").mkdir(parents=True)
    (tdir / "task.toml").write_text(
        f"""
schema_version = "1.4"

[task]
name = "fr/external-c99-toy"
version = "1.0.0"

[metadata]
source = "upstream"
repo = "toy"
{validation_toml}
""".lstrip(),
        encoding="utf-8",
    )
    (tdir / "solution/solve.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    (tdir / "solution/alternative.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    (tdir / "solution/near-miss.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    (tdir / "solution/pristine.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    (tdir / "tests/upstream-smoke.sh").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    return tdir


def test_validate_task_passes_matching_outcomes_and_writes_report(tmp_path: Path) -> None:
    tdir = _make_toy_external_task(
        tmp_path,
        """
[metadata.validation]
noop = 0
oracle = 1
alternative = 1
near-miss = 0
pristine = { behavior = 1, review = 0 }
""",
    )
    outcomes = {
        "noop": ControlOutcome(reward=0.0),
        "oracle": ControlOutcome(reward=1.0),
        "alternative": ControlOutcome(reward=1.0),
        "near-miss": ControlOutcome(reward=0.0),
        "pristine": ControlOutcome(reward=0.0, sub_scores={"behavior": 1.0, "review": 0.0}),
    }
    report_path = tmp_path / "validation/report.md"
    rep = validate_task(
        tdir,
        runner=lambda _t, v: outcomes[v],
        oracle_repeats=5,
        smoke_fn=lambda _t: (True, "ok"),
        check_leaks=False,
        report_path=report_path,
    )
    assert rep.passed is True
    assert len([r for r in rep.rows if r.control == "oracle"]) == 5
    text = report_path.read_text(encoding="utf-8")
    assert "Overall: **PASS**" in text
    assert "`pristine`" in text


def test_validate_task_fails_on_deliberately_wrong_expected_outcome(tmp_path: Path) -> None:
    tdir = _make_toy_external_task(
        tmp_path,
        """
[metadata.validation]
noop = 0
oracle = 1
alternative = 1
near-miss = 1
pristine = { behavior = 1, review = 1 }
""",
    )
    outcomes = {
        "noop": ControlOutcome(reward=0.0),
        "oracle": ControlOutcome(reward=1.0),
        "alternative": ControlOutcome(reward=1.0),
        "near-miss": ControlOutcome(reward=0.0),  # actual 0 != expected 1
        "pristine": ControlOutcome(reward=0.0, sub_scores={"behavior": 1.0, "review": 0.0}),
    }
    rep = validate_task(
        tdir,
        runner=lambda _t, v: outcomes[v],
        oracle_repeats=2,
        smoke_fn=lambda _t: (True, "ok"),
        check_leaks=False,
    )
    assert rep.passed is False
    failed = {r.control for r in rep.rows if not r.ok}
    assert failed == {"near-miss", "pristine"}
