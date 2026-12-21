import json
import shutil
from pathlib import Path

from fitting_room.scoring.report import render, repeat_rounds, summarize
from fitting_room.scoring.trial import score_trial, trial_dirs, write_scores

ROOT = Path(__file__).resolve().parents[1]


def _call(name, **arguments):
    return {
        "tool_call_id": f"c{name}{len(arguments)}",
        "function_name": name,
        "arguments": arguments,
    }


def _trial(base, name, calls, *, reward=1, exception=None, model="local/qwen4", cost=None,
           toolkit="none", native=None, run="oc-qwen4", task="fr/demo", version="1.0.0"):  # fmt: skip
    trial = base / run / name
    (trial / "agent").mkdir(parents=True)
    steps = [{"step_id": 1, "source": "user", "message": "do it"}]
    for i, call in enumerate(calls):
        steps.append({
            "step_id": i + 2, "source": "agent", "message": "",
            "metrics": {"prompt_tokens": 100, "completion_tokens": 10, "extra": {"reasoning_tokens": 3}},
            "tool_calls": [call], "observation": {"results": []},
        })  # fmt: skip
    final = {"total_prompt_tokens": 100 * len(calls), "total_completion_tokens": 10 * len(calls),
             "total_cached_tokens": 50, "total_steps": len(steps)}  # fmt: skip
    if cost is not None:
        final["total_cost_usd"] = cost
    (trial / "agent/trajectory.json").write_text(json.dumps(
        {"agent": {"name": "opencode-v2", "model_name": "openai/x"}, "steps": steps, "final_metrics": final}
    ))  # fmt: skip
    if native is not None:
        (trial / "agent/opencode-v2.txt").write_text(native)
    phase = {"started_at": "2026-12-19T10:00:00Z", "finished_at": "2026-12-19T10:05:00Z"}
    result = {
        "trial_name": name, "task_name": task, "started_at": phase["started_at"],
        "finished_at": "2026-12-19T10:06:00Z", "agent_execution": phase,
        "verifier_result": None if reward is None else {"rewards": {"reward": reward}},
        "exception_info": {"exception_type": exception} if exception else None,
    }  # fmt: skip
    (trial / "result.json").write_text(json.dumps(result))
    sidecar = {"campaign": "demo", "run": {"name": run, "model": model, "harness": "opencode", "toolkit": toolkit},
               "toolkit": {"name": toolkit}, "task": {"path": None, "version": version}}  # fmt: skip
    (trial / "fitting_room.json").write_text(json.dumps(sidecar))
    return trial


def _root(tmp_path):
    root = tmp_path / "root"
    shutil.copytree(ROOT / "configs/toolkits", root / "configs/toolkits")
    (root / "configs/prices.toml").write_text(
        '[models."zai/glm"]\ninput_per_mtok = 1.0\ncached_input_per_mtok = 0.5\noutput_per_mtok = 4.0\n'
    )
    return root


def test_repeated_calls_tests_after_edit_and_local_cost(tmp_path):
    ls = _call("bash", command="ls")
    calls = [ls, ls, ls, _call("edit", path="a.py"), _call("bash", command="uv run pytest -q")]
    scores = score_trial(_trial(tmp_path, "t1", calls), root=_root(tmp_path))
    assert scores["tool_calls"]["repeated_identical"] == 2  # three identical in a row
    assert scores["tool_calls"]["by_tool"] == {"bash": 4, "edit": 1}
    assert scores["verified_before_finishing"] is True
    assert scores["tokens"] == {"input": 500, "output": 50, "cached": 50, "reasoning": 15}
    assert (scores["cost_usd"], scores["cost_source"]) == (0.0, "local")
    assert scores["time_sec"]["agent"] == 300.0 and scores["turns"] == 5
    assert scores["tool_calls"]["failed"] is None  # no native log: unknown, not zero
    assert scores["toolkit"] is None


def test_codex_apply_patch_and_heredoc_count_as_edits(tmp_path):
    root = _root(tmp_path)
    calls = [
        _call(
            "exec_command",
            cmd="cd /work/repo && apply_patch <<'EOF'\n*** Begin Patch\n*** Update File: a.py\n@@\n-x\n+y\n*** End Patch\nEOF",
        ),
        _call("exec_command", cmd="pytest -q"),
    ]
    assert score_trial(_trial(tmp_path, "tc1", calls), root=root)["verified_before_finishing"] is True
    # Scratch /tmp heredoc should not invalidate a prior test run.
    calls2 = [
        _call("exec_command", cmd="cat > /tmp/probe.py <<'EOF'\nprint(1)\nEOF"),
        _call("exec_command", cmd="pytest -q"),
        _call("exec_command", cmd="cat > /tmp/probe2.py <<'EOF'\nprint(2)\nEOF"),
    ]
    assert score_trial(_trial(tmp_path, "tc2", calls2), root=root)["verified_before_finishing"] is None
    # Repo heredoc after last test counts as an unverified edit.
    calls3 = [
        _call("exec_command", cmd="pytest -q"),
        _call("exec_command", cmd="cat > /work/repo/answer.md <<'EOF'\nhi\nEOF"),
    ]
    assert score_trial(_trial(tmp_path, "tc3", calls3), root=root)["verified_before_finishing"] is False


def test_edit_after_last_test_and_no_edits(tmp_path):
    root = _root(tmp_path)
    late = [_call("bash", command="cargo test"), _call("write", path="x.rs")]
    assert (
        score_trial(_trial(tmp_path, "t2", late), root=root)["verified_before_finishing"] is False
    )
    reads = [_call("read", path="a.py"), _call("bash", command="pytest")]
    assert (
        score_trial(_trial(tmp_path, "t3", reads), root=root)["verified_before_finishing"] is None
    )


def test_omp_and_hermes_failed_calls_and_turn_limit(tmp_path):
    root = _root(tmp_path)
    omp_trial = _trial(tmp_path, "t-omp", [_call("bash", command="ls")])
    (omp_trial / "agent/opencode-v2.txt").unlink(missing_ok=True)
    (omp_trial / "agent/pi.txt").write_text(
        "\n".join(
            [
                json.dumps({"type": "tool_execution_end", "toolName": "bash", "isError": True}),
                json.dumps({"type": "tool_execution_end", "toolName": "read", "isError": False}),
                json.dumps(
                    {
                        "type": "message_end",
                        "message": {"stopReason": "error", "errorMessage": "max turns reached"},
                    }
                ),
            ]
        )
        + "\n"
    )
    omp_score = score_trial(omp_trial, root=root)
    assert omp_score["tool_calls"]["failed"] == 1
    assert omp_score["limits"]["turn_limit"] is True

    hermes_trial = _trial(tmp_path, "t-hermes", [_call("bash", command="ls")])
    (hermes_trial / "agent/hermes-session.jsonl").write_text(
        json.dumps(
            {
                "end_reason": "max_turns_exceeded",
                "messages": [
                    {"role": "tool", "content": json.dumps({"error": "boom"})},
                    {"role": "tool", "content": json.dumps({"exit_code": 2, "output": "fail"})},
                    {"role": "tool", "content": json.dumps({"exit_code": 0, "output": "ok"})},
                ],
            }
        )
        + "\n"
    )
    hermes_score = score_trial(hermes_trial, root=root)
    assert hermes_score["tool_calls"]["failed"] == 2
    assert hermes_score["limits"]["turn_limit"] is True

    # Empty Hermes session stays None (unknown), never 0 / False
    empty_trial = _trial(tmp_path, "t-hermes-empty", [_call("bash", command="ls")])
    (empty_trial / "agent/hermes-session.jsonl").write_text("")
    empty_score = score_trial(empty_trial, root=root)
    assert empty_score["tool_calls"]["failed"] is None
    assert empty_score["limits"]["turn_limit"] is None


def test_repeat_rounds_orders_chronologically():
    scores = [
        {
            "trial": "demo__zzz",
            "started_at": "2026-12-19T10:00:00Z",
            "task": {"name": "demo", "version": "1.0.0"},
            "correctness": {"status": "fail"},
        },
        {
            "trial": "demo__aaa",
            "started_at": "2026-12-19T11:00:00Z",
            "task": {"name": "demo", "version": "1.0.0"},
            "correctness": {"status": "pass"},
        },
    ]
    assert repeat_rounds(scores) == [0.0, 1.0]


def test_toolkit_shell_beads_and_unused_item(tmp_path):
    root = _root(tmp_path)
    calls = [
        _call("bash", command="cd repo && bd create 'x' -t task"),
        _call("bash", command="bd close x-1"),
    ]
    scores = score_trial(_trial(tmp_path, "t4", calls, toolkit="dev-stack"), root=root)
    items = scores["toolkit"]["items"]
    assert items["bd"]["calls"] == 2 and items["bd"]["checks"] == {"issue_created_and_closed": True}
    assert items["openspec"] == {
        "available": True,
        "calls": 0,
        "first_used_step": None,
        "checks": {},
    }
    closed_first = [_call("bash", command="bd close x-1"), _call("bash", command="bd create y")]
    scores = score_trial(_trial(tmp_path, "t5", closed_first, toolkit="dev-stack"), root=root)
    assert scores["toolkit"]["items"]["bd"]["checks"]["issue_created_and_closed"] is False


def test_native_failures_provider_and_priced_cost(tmp_path):
    root = _root(tmp_path)
    native = "\n".join(json.dumps({"type": "tool_use", "part": {"state": {"status": s}}})
                       for s in ("completed", "error", "error"))  # fmt: skip
    scores = score_trial(_trial(tmp_path, "t6", [_call("bash", command="x")], native=native, cost=0.25,
                                model="zai/glm"), root=root)  # fmt: skip
    assert scores["tool_calls"]["failed"] == 2
    assert (scores["cost_usd"], scores["cost_source"]) == (0.25, "provider")
    priced = score_trial(
        _trial(tmp_path, "t7", [_call("bash", command="x")], model="zai/glm"), root=root
    )
    # 100 prompt (50 cached) and 10 output tokens: (50 x 1 + 50 x 0.5 + 10 x 4) / 1e6
    assert priced["cost_source"] == "prices" and priced["cost_usd"] == 0.000115


def test_turn_limit_detection_and_report_column(tmp_path):
    root = _root(tmp_path)
    # No native log -> unknown (None).
    assert (
        score_trial(_trial(tmp_path, "tl0", [_call("bash", command="x")]), root=root)["limits"][
            "turn_limit"
        ]
        is None
    )
    # Clean OpenCode log -> False.
    clean = score_trial(
        _trial(tmp_path, "tl1", [_call("bash", command="x")], native="{}\n"), root=root
    )
    assert clean["limits"]["turn_limit"] is False
    # OpenCode turn limit -> True.
    hit = score_trial(
        _trial(
            tmp_path,
            "tl2",
            [_call("bash", command="x")],
            native=json.dumps({"type": "error", "error": "reached max turns"}) + "\n",
        ),
        root=root,
    )
    assert hit["limits"]["turn_limit"] is True
    # Claude Code error_max_turns -> True.
    t_cc = _trial(tmp_path, "tl3", [_call("bash", command="x")])
    (t_cc / "agent/claude-code.txt").write_text(json.dumps({"subtype": "error_max_turns"}) + "\n")
    assert score_trial(t_cc, root=root)["limits"]["turn_limit"] is True
    table = render([clean, hit])
    assert "| Turn limits |" in table
    assert "| 0 | 1 | 0 |" in table
    unknown = score_trial(
        _trial(tmp_path, "t8", [_call("bash", command="x")], model="other/m"), root=root
    )
    assert (unknown["cost_usd"], unknown["cost_source"]) == (None, "unknown")


def test_report_separates_infra_errors_and_shows_round_spread(tmp_path):
    root = _root(tmp_path)
    call = [_call("bash", command="x")]
    trials = [
        _trial(tmp_path, "a__1", call, reward=1, task="fr/a"),
        _trial(tmp_path, "a__2", call, reward=0, task="fr/a"),
        _trial(tmp_path, "b__1", call, reward=1, task="fr/b"),
        _trial(tmp_path, "b__2", call, reward=1, task="fr/b"),
        _trial(
            tmp_path,
            "c__1",
            call,
            reward=None,
            exception="EnvironmentStartTimeoutError",
            task="fr/c",
        ),
    ]
    assert trial_dirs([tmp_path]) == sorted(trials)
    scores = [write_scores(t, root=root) for t in trials]
    assert (trials[0] / "scores.json").is_file()
    summary = summarize(scores)
    assert (summary["trials"], summary["infra_errors"], summary["tasks"]) == (5, 1, 2)
    assert summary["pass_rate"] == 0.75 and repeat_rounds(scores) == [1.0, 0.5]
    assert summary["cost_per_pass"] == 0.0  # local model
    text = render(scores)
    assert "| local/qwen4 / opencode / none | oc-qwen4 | 2 | 5 | 75% | 50%–100% (2) |" in text
    assert (
        "## Infrastructure errors (not scored)" in text and "EnvironmentStartTimeoutError" in text
    )
