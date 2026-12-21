from __future__ import annotations

import json
from pathlib import Path

import pytest

from fitting_room.scoring.grounded import (
    _normalize_comparative,
    _validate_solo,
    discover_trials,
    eval_digest,
    evaluate_trial,
    extract_historical_baseline,
    extract_trial_attempt,
    prompt_digest,
)
from fitting_room.scoring.judge import JudgeError, load_setup
from fitting_room.scoring.report import render


def _make_task(root: Path, name: str = "demo-task") -> Path:
    task_dir = root / "tasks" / "myrepo" / name
    repo = task_dir / "environment" / "repo"
    repo.mkdir(parents=True)
    (repo / "app.py").write_text("def greet():\n    return 'hi'\n", encoding="utf-8")
    (task_dir / "task.toml").write_text('version = "1.0.0"\n', encoding="utf-8")
    (task_dir / "instruction.md").write_text(
        "<!-- evals-from-sessions canary GUID test -->\n# Fix greet\nReturn 'hello'.\n",
        encoding="utf-8",
    )
    sol = task_dir / "solution"
    sol.mkdir()
    (sol / "fix.patch").write_text(
        "--- a/app.py\n+++ b/app.py\n@@ -1,2 +1,2 @@\n def greet():\n-    return 'hi'\n+    return 'hello'\n",
        encoding="utf-8",
    )
    return task_dir


def _make_trial(root: Path, trial_name: str = "demo-task__abc1234") -> Path:
    trial = root / "results" / "run1" / "ts" / "oc-qwen4" / trial_name
    (trial / "verifier").mkdir(parents=True)
    (trial / "agent").mkdir(parents=True)
    (trial / "result.json").write_text(
        '{"trial_name": "' + trial_name + '", "verifier_result": {"rewards": {"reward": 1.0}}}\n'
    )
    (trial / "verifier" / "reward.txt").write_text("1\n")
    (trial / "verifier" / "test-stdout.txt").write_text("1 passed\n")
    traj = {
        "steps": [
            {
                "step_id": 1,
                "source": "agent",
                "message": "Updated greet to return hello.",
                "tool_calls": [
                    {
                        "tool_call_id": "c1",
                        "function_name": "edit",
                        "arguments": {
                            "filePath": "/work/myrepo/app.py",
                            "oldString": "return 'hi'",
                            "newString": "return 'hello'",
                        },
                    }
                ],
                "observation": {"results": [{"source_call_id": "c1", "content": "ok"}]},
            }
        ]
    }
    (trial / "agent" / "trajectory.json").write_text(json.dumps(traj))
    return trial


def test_extract_trial_attempt_parses_codex_apply_patch_and_heredoc(tmp_path: Path) -> None:
    task_dir = _make_task(tmp_path, "codex-task")
    trial = tmp_path / "results" / "run1" / "ts" / "codex-qwen4" / "codex-task__xyz9999"
    (trial / "verifier").mkdir(parents=True)
    (trial / "agent").mkdir(parents=True)
    traj = {
        "steps": [
            {
                "step_id": 1,
                "source": "agent",
                "message": "Done.",
                "tool_calls": [
                    {
                        "tool_call_id": "c1",
                        "function_name": "exec_command",
                        "arguments": {
                            "cmd": (
                                "cd /work/myrepo && apply_patch <<'EOF'\n"
                                "*** Begin Patch\n"
                                "*** Update File: app.py\n"
                                "@@\n"
                                " def greet():\n"
                                "-    return 'hi'\n"
                                "+    return 'hello'\n"
                                "*** Add File: notes.md\n"
                                "+# Notes\n"
                                "+Updated.\n"
                                "*** End Patch\n"
                                "EOF\n"
                            )
                        },
                    },
                    {
                        "tool_call_id": "c2",
                        "function_name": "exec_command",
                        "arguments": {
                            "cmd": "cd /work/myrepo && cat > summary.txt <<'EOF'\nAll set.\nEOF\n"
                        },
                    },
                ],
                "observation": {
                    "results": [
                        {"source_call_id": "c1", "content": "Success."},
                        {"source_call_id": "c2", "content": ""},
                    ]
                },
            }
        ]
    }
    (trial / "agent" / "trajectory.json").write_text(json.dumps(traj))
    out = tmp_path / "attempt_codex"
    ok, source = extract_trial_attempt(trial, task_dir / "environment/repo", out)
    assert ok
    assert source == "trajectory_reconstructed"
    patch = (out / "changes.patch").read_text()
    assert "-    return 'hi'" in patch
    assert "+    return 'hello'" in patch
    assert (out / "notes.md").read_text() == "# Notes\nUpdated.\n"
    assert (out / "summary.txt").read_text() == "All set.\n"


def test_extract_trial_attempt_reconstructs_diff_and_marks_source(tmp_path: Path) -> None:
    task_dir = _make_task(tmp_path)
    trial = _make_trial(tmp_path)
    out = tmp_path / "attempt"
    ok, source = extract_trial_attempt(trial, task_dir / "environment/repo", out)
    assert ok
    assert source == "trajectory_reconstructed"
    patch = (out / "changes.patch").read_text()
    assert "-    return 'hi'" in patch
    assert "+    return 'hello'" in patch
    assert "Step 1: edit" in (out / "tool_trace.txt").read_text()
    assert "Updated greet" in (out / "final_response.md").read_text()


def test_extract_historical_baseline_distinguishes_sources(tmp_path: Path) -> None:
    task_dir = _make_task(tmp_path, "doc-task")
    (task_dir / "solution" / "fix.patch").unlink()
    (task_dir / "solution" / "solve.sh").write_text(
        "#!/bin/sh\ncat > answer.md <<'EOF'\n# Answer\nHello world.\nEOF\n",
        encoding="utf-8",
    )
    out = tmp_path / "hist1"
    ok, bsrc, notes = extract_historical_baseline(task_dir, out)
    assert ok and bsrc == "solution_fallback" and notes is None
    assert "Hello world." in (out / "answer.md").read_text()

    # Explicit baseline/ takes precedence and records baseline_source="historical"
    base = task_dir / "baseline"
    base.mkdir()
    (base / "answer.md").write_text("Verbatim historical answer.\n", encoding="utf-8")
    (base / "context_notes.md").write_text(
        "Original prompt had no citation rule.\n", encoding="utf-8"
    )
    out2 = tmp_path / "hist2"
    ok2, bsrc2, notes2 = extract_historical_baseline(task_dir, out2)
    assert ok2 and bsrc2 == "historical"
    assert "Verbatim historical answer." in (out2 / "answer.md").read_text()
    assert notes2 and "citation rule" in notes2


def test_strict_verdict_validation_rejects_malformed() -> None:
    with pytest.raises(JudgeError, match="invalid overall_rating"):
        _validate_solo({"overall_rating": "Great", "trust_rating": "Trustworthy"})
    with pytest.raises(JudgeError, match="invalid trust_rating"):
        _validate_solo({"overall_rating": "Strong", "trust_rating": "Mostly"})
    with pytest.raises(JudgeError, match="invalid comparative verdict"):
        _normalize_comparative({"verdict": "Tie"}, setup_is_a=True)


def test_normalize_comparative_both_orders() -> None:
    raw = {
        "verdict": "A clearly better",
        "summary": "A was better",
        "where_A_is_better": ["x"],
        "where_B_is_better": ["y"],
    }
    as_a = _normalize_comparative(raw, setup_is_a=True)
    assert as_a["verdict"] == "setup_clearly_better"
    assert as_a["where_setup_is_better"] == ["x"]
    assert as_a["where_historical_is_better"] == ["y"]

    as_b = _normalize_comparative(raw, setup_is_a=False)
    assert as_b["verdict"] == "historical_clearly_better"
    assert as_b["where_setup_is_better"] == ["y"]
    assert as_b["where_historical_is_better"] == ["x"]


def test_evaluate_trial_static_end_to_end_and_cache_invalidation(tmp_path: Path) -> None:
    task_dir = _make_task(tmp_path)
    trial = _make_trial(tmp_path)

    responses = tmp_path / "responses.json"
    responses.write_text(
        json.dumps(
            {
                "demo-task__abc1234:solo": {
                    "overall_rating": "Strong",
                    "trust_rating": "Trustworthy",
                    "understanding": "Clear",
                    "correctness_and_judgment": "Correct",
                    "completeness": "Complete",
                    "reliability_and_grounding": "Grounded",
                    "major_issues": [],
                    "minor_issues": [],
                },
                "demo-task__abc1234:comp": {
                    "verdict": "Comparable",
                    "summary": "Both implement the same fix.",
                    "where_A_is_better": [],
                    "where_B_is_better": [],
                },
            }
        )
    )
    judge_toml = tmp_path / "static-judge.toml"
    judge_toml.write_text(
        f'id = "static-v1"\n\n[[judges]]\nname = "static-v1"\nfamily = "static"\nprovider = "static"\nmodel = "static"\nresponses = "{responses}"\n'
    )
    judge = load_setup(str(judge_toml)).judges[0]

    out = evaluate_trial(judge, trial, tmp_path / "tasks")
    assert out == trial / "grounded" / "static-v1.json"
    data = json.loads(out.read_text())
    assert data["prompt_digest"] == prompt_digest()
    assert data["eval_digest"] == eval_digest(judge, task_dir)
    assert data["solo"]["overall_rating"] == "Strong"
    assert data["solo"]["deliverable_source"] == "trajectory_reconstructed"
    assert data["solo"]["has_verifier_evidence"] is True
    assert data["comparative"]["verdict"] == "comparable"
    assert data["comparative"]["baseline_source"] == "solution_fallback"

    # Adding hindsight_notes.md invalidates eval_digest
    old_digest = data["eval_digest"]
    (task_dir / "hindsight_notes.md").write_text("Check edge case X.\n", encoding="utf-8")
    assert eval_digest(judge, task_dir) != old_digest

    # Discover skips oracle/nop and job-level result.json without trial_name
    (tmp_path / "results/run1/ts/oc-qwen4/result.json").write_text('{"job_name": "oc-qwen4"}\n')
    found = discover_trials([tmp_path / "results"])
    assert found == [trial.resolve()]


def test_report_separates_historical_and_fallback_baselines_and_relabels_pass_rate() -> None:
    base_score = {
        "trial": "t1__a",
        "run": "r1",
        "config": {"model": "qwen4", "harness": "opencode-v2"},
        "task": {"name": "t1", "version": "1.0.0", "grading": "judge_only"},
        "correctness": {"status": "pass", "reward": 1.0, "checks": {}, "exception": None},
        "limits": {"agent_timeout": False, "turn_limit": False},
        "cost_usd": 0.0,
        "tokens": {"input": 100, "output": 50},
        "time_sec": {"agent": 10.0},
        "turns": 2,
        "tool_calls": {"total": 2, "failed": 0, "repeated_identical": 0},
        "verified_before_finishing": True,
        "grounded": [
            {
                "evaluator": "helium+abc",
                "overall_rating": "Strong",
                "trust_rating": "Trustworthy",
                "major_issues": 0,
                "verdict": "setup_clearly_better",
                "baseline_source": "historical",
            }
        ],
    }
    s2 = json.loads(json.dumps(base_score))
    s2["trial"] = "t2__b"
    s2["task"]["name"] = "t2"
    s2["grounded"][0]["baseline_source"] = "solution_fallback"
    s2["grounded"][0]["verdict"] = "historical_slightly_better"

    md = render([base_score, s2])
    assert "Verifier pass rate" in md
    assert "vs Historical (B/C/W)" in md
    assert "vs Fallback ref (B/C/W)" in md
    assert "| 1 / 0 / 0 | 0 / 0 / 1 |" in md
