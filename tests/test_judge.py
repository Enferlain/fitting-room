import json
import shutil
from pathlib import Path

import pytest

from fitting_room.scoring import judge as J
from fitting_room.scoring.report import render

ROOT = Path(__file__).resolve().parents[1]
ANSWER = "The census shows twelve of eighteen rejected regions fail for several reasons."


def _root(tmp_path, replies):
    root = tmp_path / "root"
    (root / "configs/judges").mkdir(parents=True)
    shutil.copy(ROOT / "configs/model-families.toml", root / "configs/model-families.toml")
    (root / "configs/judges/replies.json").write_text(json.dumps(replies))
    panel = ""
    for name, family in (("one", "claude"), ("two", "gemma")):
        panel += (
            f'[[judges]]\nname = "{name}"\nfamily = "{family}"\nprovider = "static"\n'
            f'responses = "configs/judges/{name}.json"\n'
        )
        (root / f"configs/judges/{name}.json").write_text(json.dumps(replies.get(name, {})))
    (root / "configs/judges/panel.toml").write_text('id = "panel-v1"\n' + panel)
    task = root / "tasks/demo/census"
    (task / "tests").mkdir(parents=True)
    (task / "instruction.md").write_text("Summarize the census.\n")
    (task / "tests/rubric.md").write_text(
        "# Census\n\nGrade each item yes or no.\n\n1. Does it say regions fail for\n"
        "   several reasons?\n2. Does it name the first family to implement?\n"
    )
    return root, task


def _trial(root, task, model="local/strata/qwen4"):
    trial = root / "results/run/census__1"
    (trial / "verifier").mkdir(parents=True)
    (trial / "verifier/answer.md").write_text(ANSWER)
    (trial / "verifier/reward.txt").write_text("1\n")
    (trial / "fitting_room.json").write_text(
        json.dumps({"run": {"model": model}, "task": {"path": str(task)}})
    )
    return trial


def _reply(*items):
    return {
        "*": {"items": [dict(zip(("item", "verdict", "quote"), i, strict=True)) for i in items]}
    }


def test_example_setup_and_families():
    setup = J.load_setup("example", ROOT)
    assert setup.id == "example-v1" and {j.family for j in setup.judges} == {"claude", "gemma"}
    assert J.family_of("zai/glm-5.3-flash", ROOT) == "glm"
    assert J.family_of("local/strata/qwen4", ROOT) == "qwen"
    assert J.family_of("anthropic/claude-sonnet-5-5", ROOT) == "claude"
    # A Claude agent never gets the Claude judge; the Gemma judge remains.
    assert [j.name for j in J.eligible(setup, "anthropic/claude-x", ROOT)] == ["gemma-local"]
    single = J.Setup("solo", [J.Judge("c", "claude", "static")])
    with pytest.raises(J.JudgeError, match="agent's family"):
        J.eligible(single, "claude-opus", ROOT)


def test_rubric_items_span_lines():
    items = J.rubric_items("intro\n\n1. First\n   continued.\n2. Second?\n")
    assert items == [(1, "First continued."), (2, "Second?")]


def test_unsupported_yes_counts_as_no(tmp_path):
    files = {"answer.md": "1. **A whole-run cost gate** for `census`: " + ANSWER}
    assert J.grounded({"verdict": "yes", "quote": "twelve of  eighteen rejected"}, files) == (
        "yes",
        None,
    )
    # Inline Markdown wrappers stripped from quotes still match verbatim content.
    assert J.grounded(
        {"verdict": "yes", "quote": "A whole-run cost gate for census"}, files
    ) == ("yes", None)
    # Quotes from observable tool calls are grounded against trace.
    trace = ['write {"path": "/work/repo/ROADMAP.md", "content": "..."}']
    assert J.grounded(
        {"verdict": "yes", "quote": 'write {"path": "/work/repo/ROADMAP.md"'}, files, trace
    ) == ("yes", None)
    verdict, reason = J.grounded({"verdict": "yes", "quote": "fourteen of eighteen"}, files)
    assert verdict == "no" and "not found" in reason
    assert J.grounded({"verdict": "yes", "quote": "the"}, files)[0] == "no"
    assert J.grounded(None, files) == ("no", "no answer")


def test_panel_majority_split_and_trial_file(tmp_path):
    root, task = _root(tmp_path, {
        "one": _reply((1, "yes", "several reasons"), (2, "yes", "twelve of eighteen")),
        "two": _reply((1, "yes", "fail for several"), (2, "no", "")),
    })  # fmt: skip
    setup = J.load_setup("panel", root)
    verdict = J.judge_trial(setup, _trial(root, task), root=root)
    assert verdict["items"]["1"]["verdict"] == "yes"
    assert verdict["items"]["2"]["verdict"] == "split"  # one yes, one no: not counted
    assert (verdict["yes"], verdict["counted"], verdict["split"]) == (1, 1, 1)
    assert verdict["judge_version"].startswith("panel-v1+")
    assert (root / "results/run/census__1/judge/panel-v1.json").is_file()
    # A different rubric is a different judge version.
    version = verdict["judge_version"]
    (task / "tests/rubric.md").write_text("1. Only one item?\n")
    again = J.judge_trial(setup, root / "results/run/census__1", root=root, force=True)
    assert again["judge_version"] != version


def test_same_family_judge_skipped_for_trial(tmp_path):
    root, task = _root(tmp_path, {
        "one": _reply((1, "yes", "several reasons"), (2, "yes", "twelve of eighteen")),
        "two": _reply((1, "no", ""), (2, "no", "")),
    })  # fmt: skip
    verdict = J.judge_trial(
        J.load_setup("panel", root), _trial(root, task, "anthropic/claude-x"), root=root
    )
    assert verdict["judges"] == ["two"] and verdict["yes"] == 0


def test_calibrate_against_known_answers(tmp_path):
    root, task = _root(tmp_path, {
        "one": _reply((1, "yes", "several reasons"), (2, "no", "")),
        "two": _reply((1, "yes", "several reasons"), (2, "no", "")),
    })  # fmt: skip
    cases = tmp_path / "cases"
    for name, expected in (("reference", '"1" = "yes"\n"2" = "no"'), ("wrong", '"1" = "no"')):
        (cases / name / "submission").mkdir(parents=True)
        (cases / name / "submission/answer.md").write_text(ANSWER)
        (cases / name / "case.toml").write_text(
            f'task = "tasks/demo/census"\n[expected]\n{expected}\n'
        )
    record = J.calibrate(J.load_setup("panel", root), cases, threshold=0.8, root=root)
    by_case = {row["case"]: row for row in record["cases"]}
    assert by_case["reference"]["agreement"] == 1.0 and by_case["wrong"]["mismatched"] == ["1"]
    assert record["agreement"] == 2 / 3 and record["passed"] is False


def test_calibrate_records_rejected_quotes(tmp_path):
    root, _ = _root(tmp_path, {
        "one": _reply((1, "yes", "nonexistent verbatim quote")),
        "two": _reply((1, "yes", "nonexistent verbatim quote")),
    })  # fmt: skip
    cases = tmp_path / "cases"
    (cases / "ref/submission").mkdir(parents=True)
    (cases / "ref/submission/answer.md").write_text(ANSWER)
    (cases / "ref/case.toml").write_text('task = "tasks/demo/census"\n[expected]\n"1" = "yes"\n')
    rec = J.calibrate(J.load_setup("panel", root), cases, root=root)
    row = rec["cases"][0]
    assert row["mismatched"] == ["1"]
    assert "not found" in row["reasons"]["1"]["one"]
    assert row["quotes"]["1"]["one"] == "nonexistent verbatim quote"


def test_report_marks_uncalibrated_judge_versions():
    score = {
        "run": "r", "trial": "t", "model": "m", "harness": "h", "config": {},
        "task": {"name": "t", "version": "1"}, "correctness": {"status": "pass", "checks": {}},
        "limits": {"agent_timeout": False}, "tokens": None, "cost_usd": 0.0, "time_sec": {"agent": 1},
        "turns": 1, "tool_calls": None, "verified_before_finishing": None, "toolkit": None,
        "judged": [{"judge_version": "panel-v1+abc+def", "yes": 3, "counted": 4, "split": 1}],
    }  # fmt: skip
    assert "## Rubric verdicts: panel-v1+abc+def (provisional, not calibrated)" in render([score])
    assert "(calibrated)" in render([score], {"panel-v1+abc": True})
    assert "| r | 1 | 75% | 1 |" in render([score])


def test_claude_cli_provider_passes_model_effort_and_reads_result(tmp_path):
    fake = tmp_path / "claude"
    log = tmp_path / "argv.json"
    fake.write_text(
        "#!/usr/bin/env python3\nimport json, sys\n"
        f"json.dump(sys.argv[1:], open({str(log)!r}, 'w'))\n"
        "sys.stdin.read()\n"
        'print(json.dumps({"is_error": False, "result": "{\\"items\\": []}"}))\n'
    )
    fake.chmod(0o755)
    judge = J.Judge("opus", "claude", "claude-cli", model="claude-opus-5-5", effort="medium",
                    command=str(fake))  # fmt: skip
    assert J.ask(judge, "prompt", "*") == '{"items": []}'
    argv = json.loads(log.read_text())
    assert argv[argv.index("--model") + 1] == "claude-opus-5-5"
    assert argv[argv.index("--effort") + 1] == "medium"
    assert argv[argv.index("--tools") + 1] == ""


def test_claude_cli_provider_reports_errors(tmp_path):
    fake = tmp_path / "claude"
    fake.write_text('#!/bin/sh\necho \'{"is_error": true, "result": "not logged in"}\'\n')
    fake.chmod(0o755)
    judge = J.Judge("opus", "claude", "claude-cli", model="m", command=str(fake))
    with pytest.raises(J.JudgeError, match="not logged in"):
        J.ask(judge, "prompt", "*")


def test_agy_cli_provider_passes_stream_json_and_reads_result(tmp_path):
    fake = tmp_path / "agy"
    log = tmp_path / "call.json"
    fake.write_text(
        "#!/usr/bin/env python3\nimport json, os, sys\n"
        f"json.dump({{'argv': sys.argv[1:], 'stdin': sys.stdin.read(), 'cwd': os.getcwd()}}, "
        f"open({str(log)!r}, 'w'))\n"
        'print(json.dumps({"event": "init", "init": {}}))\n'
        'print(json.dumps({"event": "step_update", "step_update": {"step_type": "agent_response"}}))\n'
        'print(json.dumps({"event": "result", "result": {"status": "SUCCESS", "num_turns": 1, '
        '"response": "{\\"items\\": []}"}}))\n'
    )
    fake.chmod(0o755)
    judge = J.Judge("gem", "gemini", "agy-cli", model="gemini-helium-medium", effort="medium",
                    command=str(fake))  # fmt: skip
    assert J.ask(judge, "grade this", "*") == '{"items": []}'
    call = json.loads(log.read_text())
    argv = call["argv"]
    assert argv[argv.index("--model") + 1] == "gemini-helium-medium"
    assert argv[argv.index("--effort") + 1] == "medium"
    assert argv[argv.index("--input-format") + 1] == "stream-json"
    assert argv[argv.index("--output-format") + 1] == "stream-json"
    assert "--sandbox" in argv and "--disable-slash-commands" in argv
    message = json.loads(call["stdin"])
    assert message["event"] == "user" and "grade this" in message["message"]["content"]
    assert "Do not call any tools" in message["message"]["content"]
    assert Path(call["cwd"]).name.startswith("fr-judge-agy-")


def test_agy_cli_provider_rejects_errors_and_tool_use(tmp_path):
    failing = tmp_path / "agy-fail"
    failing.write_text(
        '#!/bin/sh\necho \'{"event":"result","result":{"status":"ERROR","error":"bad auth"}}\'\n'
    )
    failing.chmod(0o755)
    judge = J.Judge("gem", "gemini", "agy-cli", model="m", command=str(failing))
    with pytest.raises(J.JudgeError, match="bad auth"):
        J.ask(judge, "prompt", "*")

    tooled = tmp_path / "agy-tool"
    tooled.write_text(
        "#!/bin/sh\n"
        'echo \'{"event":"step_update","step_update":{"step_type":"tool_call"}}\'\n'
        'echo \'{"event":"result","result":{"status":"SUCCESS","num_turns":1,"response":"{}"}}\'\n'
    )
    tooled.chmod(0o755)
    judge = J.Judge("gem", "gemini", "agy-cli", model="m", command=str(tooled))
    with pytest.raises(J.JudgeError, match="unexpected tool use"):
        J.ask(judge, "prompt", "*")

    with pytest.raises(J.JudgeTooLarge, match="safe limit"):
        J.ask(judge, "x" * J.AGY_MAX_PROMPT_CHARS, "*")


def test_panel_skips_oversized_judge_and_fails_if_none_left(tmp_path, monkeypatch):
    root, task = _root(tmp_path, {
        "one": _reply((1, "yes", "several reasons"), (2, "no", "")),
        "two": _reply((1, "no", ""), (2, "no", "")),
    })  # fmt: skip
    panel = J.load_setup("panel", root)
    real_ask = J.ask

    def fake_ask(judge, prompt, key, *, workspace=None):
        if judge.name in blocked:
            raise J.JudgeTooLarge(f"judge {judge.name}: too large")
        return real_ask(judge, prompt, key, workspace=workspace)

    monkeypatch.setattr(J, "ask", fake_ask)
    blocked = {"two"}
    verdict = J.judge_submission(panel, task, {"answer.md": ANSWER}, root=root)
    assert verdict["judges"] == ["one"]
    assert list(verdict["skipped"]) == ["two"]
    assert verdict["items"]["1"]["verdict"] == "yes"
    # If every judge hits its size limit, fail loudly with JudgeTooLarge.
    blocked = {"one", "two"}
    with pytest.raises(J.JudgeTooLarge, match="could handle this prompt"):
        J.judge_submission(panel, task, {"answer.md": ANSWER}, root=root)
    cases = tmp_path / "big-cases"
    (cases / "huge/submission").mkdir(parents=True)
    (cases / "huge/submission/answer.md").write_text(ANSWER)
    (cases / "huge/case.toml").write_text('task = "tasks/demo/census"\n[expected]\n"1" = "yes"\n')
    rec = J.calibrate(panel, cases, root=root)
    assert rec["skipped_cases"] == 1 and rec["cases"][0]["skipped"]
    assert rec["agreement"] is None and rec["passed"] is False


def test_stage_workspace_and_path_traversal(tmp_path):
    ws = tmp_path / "ws"
    ws.mkdir()
    prompt = J._stage_workspace(
        ws, "Do task", [(1, "First?")], {"sub/a.md": "hello\nworld\n"}, ["read a.md"]
    )
    assert (ws / "instruction.md").read_text() == "Do task"
    assert (ws / "rubric.md").read_text() == "1. First?\n"
    assert (ws / "submission/sub/a.md").read_text() == "hello\nworld\n"
    assert "read a.md" in (ws / "tool_calls.txt").read_text()
    assert "submission/sub/a.md (2 lines" in prompt
    assert "hello" not in prompt  # file content is NOT pasted inline
    with pytest.raises(J.JudgeError, match="unsafe submission path"):
        J._stage_workspace(ws, "Do task", [(1, "First?")], {"../escape.txt": "bad"}, [])


def test_cli_workspace_readonly_guards(tmp_path):
    ws = tmp_path / "ws"
    ws.mkdir()
    # agy-cli allows read_file in workspace mode and passes --add-dir.
    ok_agy = tmp_path / "agy-ok"
    log = tmp_path / "agy-argv.json"
    ok_agy.write_text(
        "#!/usr/bin/env python3\nimport json, sys\n"
        f"json.dump(sys.argv[1:], open({str(log)!r}, 'w'))\n"
        "sys.stdin.read()\n"
        'print(json.dumps({"event":"step_update","step_update":{"step_type":"tool","tool_name":"read_file"}}))\n'
        'print(json.dumps({"event":"result","result":{"status":"SUCCESS","num_turns":1,"response":"{\\"items\\": []}"}}))\n'
    )
    ok_agy.chmod(0o755)
    gem = J.Judge("gem", "gemini", "agy-cli", model="m", command=str(ok_agy))
    assert J.ask(gem, "short prompt", "*", workspace=ws) == '{"items": []}'
    argv = json.loads(log.read_text())
    assert argv[argv.index("--add-dir") + 1] == str(ws)

    # agy-cli rejects write/shell tools even in workspace mode.
    bad_agy = tmp_path / "agy-bad"
    bad_agy.write_text(
        "#!/bin/sh\n"
        'echo \'{"event":"step_update","step_update":{"step_type":"tool","tool_name":"run_command"}}\'\n'
        'echo \'{"event":"result","result":{"status":"SUCCESS","num_turns":1,"response":"{}"}}\'\n'
    )
    bad_agy.chmod(0o755)
    with pytest.raises(J.JudgeError, match="run_command"):
        J.ask(J.Judge("gem", "gemini", "agy-cli", model="m", command=str(bad_agy)), "p", "*", workspace=ws)

    # claude-cli restricts tools to Read,Grep,Glob and adds the workspace dir.
    ok_cc = tmp_path / "cc-ok"
    cclog = tmp_path / "cc-argv.json"
    ok_cc.write_text(
        "#!/usr/bin/env python3\nimport json, sys\n"
        f"json.dump(sys.argv[1:], open({str(cclog)!r}, 'w'))\n"
        "sys.stdin.read()\n"
        'print(json.dumps({"is_error": False, "result": "{\\"items\\": []}"}))\n'
    )
    ok_cc.chmod(0o755)
    cc = J.Judge("opus", "claude", "claude-cli", model="m", command=str(ok_cc))
    assert J.ask(cc, "short prompt", "*", workspace=ws) == '{"items": []}'
    ccargv = json.loads(cclog.read_text())
    assert ccargv[ccargv.index("--tools") + 1] == "Read,Grep,Glob"
    assert ccargv[ccargv.index("--allowedTools") + 1] == "Read,Grep,Glob"
    assert ccargv[ccargv.index("--add-dir") + 1] == str(ws)


def test_calibrate_accepts_multiple_case_dirs(tmp_path):
    root, task = _root(tmp_path, {
        "one": _reply((1, "yes", "several reasons"), (2, "no", "")),
        "two": _reply((1, "yes", "several reasons"), (2, "no", "")),
    })  # fmt: skip
    pos, neg = tmp_path / "pos", tmp_path / "neg"
    for base, name, expected in (
        (pos, "ref", '"1" = "yes"'),
        (neg, "orig", '"2" = "no"'),
    ):
        (base / name / "submission").mkdir(parents=True)
        (base / name / "submission/answer.md").write_text(ANSWER)
        (base / name / "case.toml").write_text(
            f'task = "tasks/demo/census"\n[expected]\n{expected}\n'
        )
    record = J.calibrate(J.load_setup("panel", root), [pos, neg], threshold=0.8, root=root)
    assert {row["case"] for row in record["cases"]} == {"ref", "orig"}
    assert record["sources"] == [str(pos), str(neg)]
    assert record["agreement"] == 1.0 and record["passed"] is True
