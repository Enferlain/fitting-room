import json

from fitting_room.tasks import claims

EXPECTED = {
    "ledger": [{"call": "a", "dispatched": True}, {"call": "b", "dispatched": False}],
    "interpretation": {"key": "stable_id", "exactly_once": False},
}


def _run(tmp_path, answer, *extra, env=None, monkeypatch=None):
    (tmp_path / "expected.json").write_text(json.dumps(EXPECTED))
    path = tmp_path / "answer.json"
    if answer is not None:
        path.write_text(answer if isinstance(answer, str) else json.dumps(answer))
    if env is not None:
        monkeypatch.setenv("CLAIM_THRESHOLD", env)
    logs = tmp_path / "logs"
    claims.main([str(tmp_path / "expected.json"), str(path), str(logs), *extra])
    return json.loads((logs / "claims.json").read_text()), (logs / "reward.txt").read_text()


def test_full_answer_passes(tmp_path):
    result, reward = _run(tmp_path, EXPECTED)
    assert (result["passed"], result["total"], result["failed"], reward) == (7, 7, [], "1\n")


def test_partial_answer_fails_at_default_threshold_and_names_claims(tmp_path):
    wrong = json.loads(json.dumps(EXPECTED))
    wrong["ledger"][1]["dispatched"] = True
    result, reward = _run(tmp_path, wrong)
    assert (result["passed"], result["threshold"], reward) == (6, 7, "0\n")
    assert result["failed"] == ["/ledger/1/dispatched"]


def test_threshold_from_argument_or_task_env(tmp_path, monkeypatch):
    wrong = json.loads(json.dumps(EXPECTED))
    wrong["interpretation"]["key"] = "checkpoint_id"
    assert _run(tmp_path, wrong, "--threshold", "6")[1] == "1\n"
    assert _run(tmp_path, wrong, env="6", monkeypatch=monkeypatch)[1] == "1\n"


def test_missing_malformed_and_symlinked_answers_score_zero(tmp_path, monkeypatch):
    result, reward = _run(tmp_path, None)
    assert (result["answer"], result["passed"], reward) == ("missing or malformed", 0, "0\n")
    result, reward = _run(tmp_path, "{not json")
    assert (result["answer"], reward) == ("missing or malformed", "0\n")
    target = tmp_path / "real.json"
    target.write_text(json.dumps(EXPECTED))
    (tmp_path / "answer.json").unlink()
    (tmp_path / "answer.json").symlink_to(target)
    assert claims.read_answer(str(tmp_path / "answer.json")) is None
    (tmp_path / "answer.json").unlink()
    monkeypatch.setenv("CLAIM_THRESHOLD", "0")
    result, reward = _run(tmp_path, "[]")  # a parsed answer can still meet a zero threshold
    assert reward == "1\n"
