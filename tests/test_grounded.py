from __future__ import annotations

import json
from pathlib import Path

from fitting_room.scoring.grounded import (
    _normalize_comparative,
    discover_trials,
    evaluate_trial,
    extract_historical_baseline,
    extract_trial_attempt,
    prompt_digest,
)
from fitting_room.scoring.judge import load_setup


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
    (trial / "result.json").write_text('{"verifier_result": {"rewards": {"reward": 1.0}}}\n')
    (trial / "verifier" / "reward.txt").write_text("1\n")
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


def test_extract_trial_attempt_reconstructs_diff_and_trace(tmp_path: Path) -> None:
    task_dir = _make_task(tmp_path)
    trial = _make_trial(tmp_path)
    out = tmp_path / "attempt"
    ok = extract_trial_attempt(trial, task_dir / "environment/repo", out)
    assert ok
    patch = (out / "changes.patch").read_text()
    assert "-    return 'hi'" in patch
    assert "+    return 'hello'" in patch
    assert "Step 1: edit" in (out / "tool_trace.txt").read_text()
    assert "Updated greet" in (out / "final_response.md").read_text()


def test_extract_historical_baseline_heredoc_and_explicit(tmp_path: Path) -> None:
    task_dir = _make_task(tmp_path, "doc-task")
    (task_dir / "solution" / "fix.patch").unlink()
    (task_dir / "solution" / "solve.sh").write_text(
        "#!/bin/sh\ncat > answer.md <<'EOF'\n# Answer\nHello world.\nEOF\n",
        encoding="utf-8",
    )
    out = tmp_path / "hist1"
    ok, notes = extract_historical_baseline(task_dir, out)
    assert ok and notes is None
    assert "Hello world." in (out / "answer.md").read_text()

    # Explicit baseline/ takes precedence and carries context_notes.md
    base = task_dir / "baseline"
    base.mkdir()
    (base / "answer.md").write_text("Verbatim historical answer.\n", encoding="utf-8")
    (base / "context_notes.md").write_text("Original prompt had no citation rule.\n", encoding="utf-8")
    out2 = tmp_path / "hist2"
    ok2, notes2 = extract_historical_baseline(task_dir, out2)
    assert ok2
    assert "Verbatim historical answer." in (out2 / "answer.md").read_text()
    assert notes2 and "citation rule" in notes2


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


def test_evaluate_trial_static_end_to_end_and_cache(tmp_path: Path) -> None:
    _make_task(tmp_path)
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
    assert data["solo"]["overall_rating"] == "Strong"
    assert data["solo"]["trust_rating"] == "Trustworthy"
    assert data["comparative"]["verdict"] == "comparable"

    # Discover skips oracle/nop and finds our trial
    found = discover_trials([tmp_path / "results"])
    assert found == [trial.resolve()]
