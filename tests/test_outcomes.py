import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from harbor.agents.installed.base import ApiUsageLimitError, NonZeroAgentExitCodeError
from harbor.environments.base import ExecResult

from fitting_room.adapters.omp import OhMyPi
from fitting_room.outcomes import Status, classify, classify_trial_dir, tally


def result(reward=None, exc_type=None, msg="", reward_valid=True):
    r = {"reward_valid": reward_valid, "exception_info": None, "verifier_result": None}
    if reward is not None:
        r["verifier_result"] = {"rewards": {"reward": reward}}
    if exc_type:
        r["exception_info"] = {"exception_type": exc_type, "exception_message": msg}
    return r


def test_pass_and_fail():
    assert classify(result(1.0)).status is Status.PASS
    assert classify(result(0.0)).status is Status.FAIL


def test_unreachable_endpoint_is_infrastructure_error_and_excluded_from_pass_rate():
    # What Harbor records when the agent cannot reach its model endpoint for the whole trial.
    unreachable = result(
        exc_type="NetworkConnectionError",
        msg="Connection refused: http://host.docker.internal:18080/v1",
        reward_valid=False,
    )
    outcomes = [classify(result(1.0)), classify(result(0.0)), classify(unreachable)]
    assert outcomes[2].status is Status.INFRA_ERROR
    t = tally(outcomes)
    assert (t.passed, t.failed, t.infra_errors) == (1, 1, 1)
    assert t.pass_rate == 0.5  # not 1/3


def test_setup_failures_are_infrastructure_errors():
    for exc in (
        "SandboxBuildFailedError", "EnvironmentStartTimeoutError", "ApiRateLimitError",
        "ApiUsageLimitError",
    ):
        assert classify(result(exc_type=exc)).status is Status.INFRA_ERROR


def test_agent_timeout_is_counted_independently_of_verifier_result():
    passed = classify(result(1.0, exc_type="AgentTimeoutError"))
    failed = classify(result(0.0, exc_type="AgentTimeoutError"))
    no_reward = classify(result(exc_type="AgentTimeoutError"))
    verifier_timeout = classify(result(exc_type="VerifierTimeoutError"))
    assert passed.status is Status.PASS and passed.agent_timed_out
    assert failed.status is Status.FAIL and failed.agent_timed_out
    assert no_reward.status is Status.INFRA_ERROR and no_reward.agent_timed_out
    assert verifier_timeout.status is Status.INFRA_ERROR and not verifier_timeout.agent_timed_out
    totals = tally([passed, failed, no_reward, verifier_timeout])
    assert totals.pass_rate == 0.5
    assert totals.agent_timeouts == 3


def test_unknown_exception_type_is_infrastructure_error():
    assert classify(result(0.0, exc_type="KeyError")).status is Status.INFRA_ERROR


def test_missing_reward_is_infrastructure_error():
    assert classify(result()).status is Status.INFRA_ERROR


def test_multiple_rewards_pass_only_if_all_full():
    r = {"verifier_result": {"rewards": {"a": 1.0, "b": 0.5}}}
    assert classify(r).status is Status.FAIL
    assert classify({"verifier_result": {"rewards": {"a": 1, "b": 1}}}).status is Status.PASS


def test_pass_rate_none_when_nothing_scored():
    assert tally([classify(result(exc_type="SandboxBuildFailedError"))]).pass_rate is None


_QUOTA = "429 Usage limit reached for 5 hour.\nUsage limit reached for 5 hour (type=1308)"


def _omp_log(ending):
    events = [
        {"type": "tool_execution_end", "toolName": "edit"},
        {"type": "message_end", "message": ending},
        {"type": "auto_retry_end", "success": False},
    ]
    return "".join(json.dumps(event) + "\n" for event in events)


def _quota_ending():
    return {"role": "assistant", "provider": "zai", "stopReason": "error", "errorMessage": _QUOTA}


def test_omp_adapter_classifies_quota_after_tool_activity(tmp_path):
    agent = OhMyPi(logs_dir=tmp_path, model_name="zai/glm-5.3-flash")
    command = "pi --print --mode json --session-dir /logs/agent/pi/sessions"
    failed = ExecResult(stdout=_omp_log(_quota_ending()), return_code=1)
    environment = SimpleNamespace(exec=AsyncMock(return_value=failed))
    with pytest.raises(ApiUsageLimitError):
        asyncio.run(agent.exec_as_agent(environment, command))
    assert "omp --print --mode json" in environment.exec.await_args.kwargs["command"]

    recovered = _omp_log({"role": "assistant", "provider": "zai", "stopReason": "stop"})
    failed.stdout += recovered
    with pytest.raises(NonZeroAgentExitCodeError) as err:
        asyncio.run(agent.exec_as_agent(environment, command))
    assert type(err.value) is NonZeroAgentExitCodeError


@pytest.mark.parametrize(
    ("agent", "exc_type", "assistant_fields", "expected"),
    [
        ("omp", "NonZeroAgentExitCodeError", {}, "ApiUsageLimitError"),
        ("omp", "NetworkConnectionError", {}, "ApiUsageLimitError"),
        ("omp", "NonZeroAgentExitCodeError", {"role": "toolResult"}, "NonZeroAgentExitCodeError"),
        ("omp", "NonZeroAgentExitCodeError", {"stopReason": "stop"}, "NonZeroAgentExitCodeError"),
        ("omp", "NonZeroAgentExitCodeError", {"provider": "openai"}, "NonZeroAgentExitCodeError"),
        ("omp", "NonZeroAgentExitCodeError", {"errorMessage": "429 Busy"}, "NonZeroAgentExitCodeError"),
        ("omp", "NonZeroAgentExitCodeError", None, "NonZeroAgentExitCodeError"),
        ("codex", "NonZeroAgentExitCodeError", {}, "NonZeroAgentExitCodeError"),
    ],
)
def test_classify_existing_trial_checks_native_omp_quota_only(
    tmp_path, agent, exc_type, assistant_fields, expected,
):
    raw = result(1.0, exc_type=exc_type)
    raw["agent_info"] = {"name": agent}
    (tmp_path / "result.json").write_text(json.dumps(raw))
    if assistant_fields is not None:
        (tmp_path / "agent").mkdir()
        (tmp_path / "agent/pi.txt").write_text(_omp_log(_quota_ending() | assistant_fields))

    outcome = classify_trial_dir(tmp_path)
    assert outcome.exception_type == expected
    if expected == "ApiUsageLimitError":
        assert outcome.status is Status.INFRA_ERROR and outcome.reward is None
    else:
        assert outcome.status is Status.PASS and outcome.reward == 1.0
    assert json.loads((tmp_path / "result.json").read_text()) == raw
