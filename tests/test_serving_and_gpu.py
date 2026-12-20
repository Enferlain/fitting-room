import json
from unittest.mock import patch

import pytest
from typer.testing import CliRunner

from fitting_room.cli import app
from fitting_room.config import (
    Campaign,
    CampaignConfig,
    ConfigRoot,
    GpuPlan,
    RunConfig,
    TaskSelector,
)
from fitting_room.podman_host import check_task_gpu
from fitting_room.runner import check_gpu_split, run_campaign
from fitting_room.serving.launcher import profile_gpus, read_smoke, write_smoke
from fitting_room.store import StoreError

GPU_A = "GPU-aaaaaaaa-1111-2222-3333-444444444444"
GPU_B = "GPU-bbbbbbbb-1111-2222-3333-444444444444"


def _fake_smi(stdout: str):
    class Result:
        pass

    r = Result()
    r.stdout = stdout
    return r


def test_check_task_gpu_validates_uuid_and_vram():
    with patch("fitting_room.podman_host.subprocess.run") as run:
        run.return_value = _fake_smi(f"{GPU_A}, 10240\n")
        check_task_gpu(GPU_A, {"PATH": "/bin"}, min_vram_gb=8)
        with pytest.raises(StoreError, match="below required 12 GiB"):
            check_task_gpu(GPU_A, {"PATH": "/bin"}, min_vram_gb=12)
        with pytest.raises(StoreError, match="missing from the WSL GPU inventory"):
            check_task_gpu(GPU_B, {"PATH": "/bin"})


def test_profile_gpus_and_check_gpu_split(tmp_path):
    cfg = tmp_path / "serving/p.yaml"
    cfg.parent.mkdir(parents=True)
    cfg.write_text(f'models:\n  m:\n    env:\n      - "CUDA_VISIBLE_DEVICES={GPU_A}"\n')
    assert profile_gpus(cfg) == {GPU_A.lower()}

    root = ConfigRoot(tmp_path)
    local_run = RunConfig(
        name="oc-local",
        harness="opencode",
        harness_version="2.2.6",
        model="local/m",
        effort="medium",
        serving_profile="p",
    )
    same = Campaign(
        config=CampaignConfig(
            name="c",
            runs=["oc-local"],
            tasks=TaskSelector(include=["tasks/*"]),
            gpu=GpuPlan(serving_gpu=GPU_A, task_gpu=GPU_A),
        ),
        runs=[local_run],
    )
    with pytest.raises(StoreError, match="must differ"):
        check_gpu_split(same, root, needs_gpu=True)

    # Even without explicit serving_gpu, detect collision with profile YAML's pinned UUID.
    pinned = Campaign(
        config=CampaignConfig(
            name="c",
            runs=["oc-local"],
            tasks=TaskSelector(include=["tasks/*"]),
            gpu=GpuPlan(task_gpu=GPU_A),
        ),
        runs=[local_run],
    )
    with pytest.raises(StoreError, match="uses task_gpu"):
        check_gpu_split(pinned, root, needs_gpu=True)

    split = Campaign(
        config=CampaignConfig(
            name="c",
            runs=["oc-local"],
            tasks=TaskSelector(include=["tasks/*"]),
            gpu=GpuPlan(serving_gpu=GPU_A, task_gpu=GPU_B),
        ),
        runs=[local_run],
    )
    check_gpu_split(split, root, needs_gpu=True)


def test_smoke_record_and_run_campaign_skips_failed_smoke(tmp_path, capsys):
    work = tmp_path / "work"
    results = tmp_path / "results"
    cfg_root = tmp_path / "configs"
    (cfg_root / "arms/stock").mkdir(parents=True)
    (cfg_root / "toolkits/none").mkdir(parents=True)
    (cfg_root / "serving").mkdir(parents=True)
    (cfg_root / "serving/p.yaml").write_text("models: {}\n")
    write_smoke(work, "p", "opencode", passed=False, reason="missing --jinja")
    assert read_smoke(work, "p", "opencode")["passed"] is False

    run = RunConfig(
        name="oc-local",
        harness="opencode",
        harness_version="2.2.6",
        model="local/m",
        effort="medium",
        serving_profile="p",
    )
    campaign = Campaign(
        config=CampaignConfig(name="c", runs=["oc-local"], tasks=TaskSelector(include=["t"])),
        runs=[run],
        task_dirs=[tmp_path / "t"],
    )
    assert run_campaign(campaign, results, ConfigRoot(cfg_root), work_dir=work) == []
    assert "smoke gate failed (missing --jinja)" in capsys.readouterr().out


def test_fr_judge_show_prints_comments_and_quotes(tmp_path):
    trial = tmp_path / "demo__1"
    (trial / "judge").mkdir(parents=True)
    (trial / "result.json").write_text(json.dumps({"trial_name": "demo__1"}))
    (trial / "judge/gemini-helium-medium-v1.json").write_text(
        json.dumps(
            {
                "judge_version": "gemini-helium-medium-v1+abc+def",
                "yes": 1,
                "counted": 2,
                "split": 0,
                "items": {
                    "1": {"question": "Did it check A?", "verdict": "yes", "reasons": {}},
                    "2": {"question": "Did it check B?", "verdict": "no", "reasons": {}},
                },
                "raw": {
                    "gemini-helium": {
                        "1": {"quote": "checked A carefully", "note": "Verified in file."},
                        "2": {"quote": "", "note": "B was never mentioned."},
                    }
                },
            }
        )
    )
    out = CliRunner().invoke(app, ["judge", "show", str(tmp_path)])
    assert out.exit_code == 0
    assert "1/2 yes" in out.stdout
    assert "quote: checked A carefully" in out.stdout
    assert "note: B was never mentioned." in out.stdout
