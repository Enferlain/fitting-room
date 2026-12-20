"""Execute campaigns through Harbor (spec: benchmark-runs; design D4).

One Harbor job per run configuration, so every trial in a job shares exactly one
resolved configuration (harness, model, arm, toolkit, serving profile). Harbor is
driven through its CLI with a generated JobConfig file, which is kept next to the
results for provenance.
"""

from __future__ import annotations

import datetime as dt
import json
import subprocess
import tomllib
from collections.abc import Callable
from contextlib import ExitStack
from dataclasses import dataclass, field
from pathlib import Path

from fitting_room.bench_env import split_env, task_env
from fitting_room.bench_native import ensure_environment
from fitting_room.config import Campaign, ConfigError, ConfigRoot, RunConfig
from fitting_room.environments.cache import cache_mounts, validate_cache_paths
from fitting_room.environments.podman import IMPORT_PATH, task_repo, validate_gpu
from fitting_room.harness_store import BINARIES, ensure_harness
from fitting_room.podman_host import (
    BASE_IMAGE_NAMES,
    check_storage,
    check_task_gpu,
    local_podman_env,
    podman_host_env,
)
from fitting_room.provenance import write_sidecars
from fitting_room.providers import PROVIDERS, stage_certs, write_ca_overlay
from fitting_room.store import StoreError, store_lock, wsl_path
from fitting_room.tasks.materialize import MaterializeError, snapshot_lock
from fitting_room.toolkits import Toolkit, ensure_toolkit, load_toolkit, unsupported

JOB_CONFIG_NAME = "job-config.json"
# Variables that make Harbor upload a host login (e.g. ~/.codex/auth.json) into the
# sandbox. Benchmarks never use subscription logins, so they are never passed through.
HOST_LOGIN_VARS = frozenset({"CODEX_AUTH_JSON_PATH", "CODEX_FORCE_AUTH_JSON"})


@dataclass(frozen=True)
class AgentSpec:
    """How Harbor should run one harness for one run configuration."""

    name: str | None = None
    import_path: str | None = None
    model_name: str | None = None
    kwargs: dict | None = None
    env: dict | None = None
    base_url: str | None = None
    api_key_name: str | None = None
    # Placeholder credentials Harbor must find in its own environment (never real keys).
    host_env: dict = field(default_factory=dict)
    needs_agent_vault_ca: bool = False
    extra_allowed_hosts: tuple[str, ...] = ()

    def to_job_agent(self) -> dict:
        out: dict = {}
        if self.import_path:
            out["import_path"] = self.import_path
        else:
            out["name"] = self.name
        if self.model_name:
            out["model_name"] = self.model_name
        if self.kwargs:
            out["kwargs"] = self.kwargs
        if self.env:
            out["env"] = self.env
        if self.base_url:
            out["base_url"] = self.base_url
        if self.api_key_name:
            out["model_api_key_name"] = self.api_key_name
        if self.extra_allowed_hosts:
            out["extra_allowed_hosts"] = list(self.extra_allowed_hosts)
        return out


def _model_id(run: RunConfig) -> str:
    return (run.model or "").split("/", 1)[1]


def _claude_code_zai(run: RunConfig) -> AgentSpec:
    p = PROVIDERS["zai"]
    return AgentSpec(
        import_path="fitting_room.adapters.pinned:FrClaudeCode",
        model_name=f"anthropic/{_model_id(run)}",
        kwargs={"version": run.harness_version, "reasoning_effort": run.effort},
        base_url=p.anthropic_base_url,
        api_key_name="ANTHROPIC_AUTH_TOKEN",
        host_env={"ANTHROPIC_AUTH_TOKEN": p.placeholder_key},
        needs_agent_vault_ca=True,
        extra_allowed_hosts=p.allowed_hosts,
    )


def _opencode_local(run: RunConfig) -> AgentSpec:
    # OpenCode expresses effort as a model variant; llama.cpp models have none, so the
    # configured effort is recorded in the sidecar but not passed.
    p = PROVIDERS["local"]
    return AgentSpec(
        import_path="fitting_room.adapters.pinned:FrOpenCode",
        model_name=f"openai/{_model_id(run)}",
        kwargs={"version": run.harness_version},
        base_url=run.local_base_url,
        host_env={"OPENAI_API_KEY": p.placeholder_key},
        extra_allowed_hosts=p.allowed_hosts,
    )


def _omp_zai(run: RunConfig) -> AgentSpec:
    # Oh My Pi's built-in zai provider reads ZAI_API_KEY and picks z.ai's API per model.
    p = PROVIDERS["zai"]
    key = {"ZAI_API_KEY": p.placeholder_key}
    return AgentSpec(
        import_path="fitting_room.adapters.omp:OhMyPi",
        model_name=f"zai/{_model_id(run)}",
        kwargs={"version": run.harness_version, "reasoning_effort": run.effort},
        api_key_name="ZAI_API_KEY",
        env=key,
        host_env=key,
        needs_agent_vault_ca=True,
        extra_allowed_hosts=p.allowed_hosts,
    )


def _codex_local(run: RunConfig) -> AgentSpec:
    # Codex only speaks the Responses API; llama-server serves /v1/responses.
    p = PROVIDERS["local"]
    return AgentSpec(
        import_path="fitting_room.adapters.pinned:FrCodex",
        model_name=f"openai/{_model_id(run)}",
        kwargs={
            "version": run.harness_version,
            "reasoning_effort": run.effort,
            "disable_web_search": True,
        },
        base_url=run.local_base_url,
        host_env={"OPENAI_API_KEY": p.placeholder_key},
        extra_allowed_hosts=p.allowed_hosts,
    )


def _hermes(run: RunConfig) -> AgentSpec:
    # Hermes's native zai provider reads GLM_API_KEY; GLM_BASE_URL pins the coding endpoint.
    # Local models go through its OpenAI provider, which honours OPENAI_BASE_URL.
    p = PROVIDERS[run.provider or ""]
    common = {
        "import_path": "fitting_room.adapters.hermes:FrHermes",
        "kwargs": {"version": run.harness_version, "reasoning_effort": run.effort},
        "extra_allowed_hosts": p.allowed_hosts,
    }
    if run.provider == "zai":
        key = {"GLM_API_KEY": p.placeholder_key}
        return AgentSpec(
            model_name=f"zai/{_model_id(run)}",
            api_key_name="GLM_API_KEY",
            env={**key, "GLM_BASE_URL": p.openai_base_url or ""},
            host_env=key,
            needs_agent_vault_ca=True,
            **common,
        )
    key = {"OPENAI_API_KEY": p.placeholder_key}
    return AgentSpec(
        model_name=f"openai/{_model_id(run)}",
        base_url=run.local_base_url,
        api_key_name="OPENAI_API_KEY",
        env=key,
        host_env=key,
        **common,
    )


#: Harness x provider pairs that have passed a smoke run (docs/harnesses.md).
#: Anything else is refused rather than scored.
SUPPORTED: dict[tuple[str, str], Callable[[RunConfig], AgentSpec]] = {
    ("claude-code", "zai"): _claude_code_zai,
    ("opencode", "local"): _opencode_local,
    ("omp", "zai"): _omp_zai,
    ("codex", "local"): _codex_local,
    ("hermes", "zai"): _hermes,
    ("hermes", "local"): _hermes,
}


def agent_spec_for(run: RunConfig) -> AgentSpec:
    """Map a run configuration to a Harbor agent."""
    if run.harness in ("oracle", "nop"):
        return AgentSpec(name=run.harness)
    build = SUPPORTED.get((run.harness, run.provider or ""))
    if build is None:
        raise ConfigError(
            [
                f"run '{run.name}': harness '{run.harness}' with provider '{run.provider}' "
                "is not supported yet (no passing smoke run)"
            ]
        )
    return build(run)


def build_job_config(
    run: RunConfig,
    task_dirs: list[Path],
    repeats: int,
    jobs_dir: Path,
    agent: AgentSpec,
    extra_compose: list[Path] | None = None,
    toolkit: Toolkit | None = None,
    arm: object | None = None,
    *,
    agent_timeout_multiplier: float | None = None,
    podman_options: dict,
    n_concurrent_trials: int,
) -> dict:
    job_agent = agent.to_job_agent()
    if toolkit is not None and agent.name not in ("oracle", "nop"):
        if servers := toolkit.mcp_servers():
            job_agent["mcp_servers"] = servers
        if skills := toolkit.skill_dirs():
            job_agent["skills"] = skills
    if (
        arm is not None
        and agent.name not in ("oracle", "nop")
        and not getattr(arm, "is_empty", True)
    ):
        from fitting_room.arms import arm_env_vars

        env = dict(job_agent.get("env") or {})
        env.update(arm_env_vars(arm))  # type: ignore[arg-type]
        if env:
            job_agent["env"] = env
        if run.harness == "claude-code" and getattr(arm, "system_append", ""):
            kwargs = dict(job_agent.get("kwargs") or {})
            kwargs["append_system_prompt"] = arm.system_append  # type: ignore[attr-defined]
            job_agent["kwargs"] = kwargs
    cfg = {
        "job_name": run.name,
        "jobs_dir": str(jobs_dir),
        "n_attempts": repeats,
        "n_concurrent_trials": n_concurrent_trials,
        "quiet": True,
        "agents": [job_agent],
        "tasks": [{"path": str(p)} for p in task_dirs],
        "environment": {"import_path": IMPORT_PATH, "delete": False, "kwargs": podman_options},
    }
    if extra_compose:
        cfg["environment"]["extra_docker_compose"] = [str(p) for p in extra_compose]
    if agent_timeout_multiplier is not None:
        cfg["agent_timeout_multiplier"] = agent_timeout_multiplier
    return cfg


@dataclass
class JobResult:
    run: RunConfig
    job_dir: Path
    returncode: int


HarborInvoker = Callable[[Path, dict], int]


def invoke_harbor(job_config_path: Path, host_env: dict) -> int:
    """Run `harbor run -c <file>` with placeholder credentials in its environment."""
    env = {k: v for k, v in local_podman_env().items() if k not in HOST_LOGIN_VARS}
    env.update(host_env)
    return subprocess.call(["harbor", "run", "-c", str(job_config_path), "-y", "-q"], env=env)


def campaign_output_dir(results_root: Path, campaign_name: str, now: dt.datetime | None) -> Path:
    stamp = (now or dt.datetime.now()).strftime("%Y%m%d-%H%M%S")
    return results_root / campaign_name / stamp


def _podman_tasks(
    tasks: list[Path], task_gpu: str | None
) -> tuple[dict[Path, str | None], bool, float]:
    selected = {}
    needs_gpu = False
    max_vram_gb = 0.0
    for task in tasks:
        cfg = tomllib.loads((task / "task.toml").read_text())
        env = cfg.get("environment", {})
        meta = cfg.get("metadata", {})
        repo = task_repo(task)
        img = env.get("docker_image")
        if not isinstance(img, str) or img not in BASE_IMAGE_NAMES:
            raise StoreError(f"{task} must use the prebuilt Podman base image")
        task = wsl_path(task, "task")
        definition = task / "environment"
        if any((definition / name).exists() for name in ("Dockerfile", "docker-compose.yaml")):
            raise StoreError(f"{task}: remove the old environment definition for Podman")
        if repo is not None:
            if not definition.is_dir():
                raise StoreError(f"{task}: run fr task materialize first")
            with snapshot_lock(definition, exclusive=False):
                snapshot = wsl_path(definition / "repo", "snapshot")
                if not (snapshot / ".git").is_dir():
                    raise StoreError(f"{task}: run fr task materialize first")
        verifier = cfg.get("verifier", {})
        if verifier.get("environment_mode") == "separate" or verifier.get("environment"):
            raise StoreError(f"{task}: fitting-room Podman currently requires a shared verifier")
        gpus = env.get("gpus", 0)
        validate_gpu(gpus, task_gpu)
        if gpus:
            needs_gpu = True
            vram = meta.get("gpu_vram_gb") or env.get("gpu_vram_gb") or 0
            if isinstance(vram, int | float):
                max_vram_gb = max(max_vram_gb, float(vram))
        if task in selected:
            raise StoreError(f"Duplicate Podman task path: {task}")
        selected[task] = task_env(task) if repo is not None else None
    return selected, needs_gpu, max_vram_gb


def check_gpu_split(campaign: Campaign, root: ConfigRoot, needs_gpu: bool) -> None:
    """Refuse placing GPU tasks on the same GPU as a campaign's local serving profile."""
    if not needs_gpu:
        return
    local_runs = [r for r in campaign.runs if r.is_local]
    if not local_runs:
        return
    serving_gpu = campaign.config.gpu.serving_gpu
    task_gpu = campaign.config.gpu.task_gpu
    if serving_gpu and task_gpu and serving_gpu.lower() == task_gpu.lower():
        raise StoreError(f"Campaign [gpu] serving_gpu and task_gpu must differ ({task_gpu})")
    if task_gpu:
        from fitting_room.serving.launcher import profile_gpus

        for run in local_runs:
            if run.serving_profile:
                pinned = profile_gpus(root.serving / f"{run.serving_profile}.yaml")
                if task_gpu.lower() in pinned:
                    raise StoreError(
                        f"run '{run.name}': serving profile '{run.serving_profile}' uses "
                        f"task_gpu {task_gpu}; pick a separate GPU for serving vs tasks"
                    )


#: z.ai plan limit (user, standing rule): never more than 2 concurrent GLM sessions.
GLM_MAX_CONCURRENT = 2


def concurrent_trials(run: RunConfig, requested: int) -> int:
    """Trials Harbor may run at once for this run config (GLM runs are capped)."""
    return min(requested, GLM_MAX_CONCURRENT) if run.provider == "zai" else requested


def _run_mounts(run: RunConfig, toolkit: Toolkit, store: Path) -> dict:
    mounts = {}
    if run.harness in BINARIES:
        if not run.harness_version:
            raise StoreError(f"Run '{run.name}' must pin {run.harness}")
        mounts["harness_path"] = str(ensure_harness(run.harness, run.harness_version, store))
    if toolkit.store:
        mounts["toolkit_path"] = str(ensure_toolkit(toolkit, store))
        mounts["toolkit_beads"] = "bd" in toolkit.store
    return mounts


def run_campaign(
    campaign: Campaign,
    results_root: Path,
    root: ConfigRoot,
    *,
    invoke: HarborInvoker = invoke_harbor,
    now: dt.datetime | None = None,
    work_dir: Path | None = None,
    endpoint_check: Callable[[str], bool] | None = None,
) -> list[JobResult]:
    """Run every configuration of a validated campaign. Validation already happened in
    load_campaign; agent mapping is checked for *all* runs before the first job starts."""
    specs: dict[str, AgentSpec] = {}
    problems: list[str] = []
    toolkits: dict[str, Toolkit] = {}
    for run in campaign.runs:
        try:
            specs[run.name] = agent_spec_for(run)
        except ConfigError as err:
            problems.extend(err.problems)
        try:
            toolkits[run.name] = load_toolkit(root.toolkits, run.toolkit)
        except ValueError as err:
            problems.append(f"run '{run.name}': {err}")
            continue
        if bad := unsupported(run.harness, toolkits[run.name]):
            problems.append(
                f"run '{run.name}': harness {run.harness} cannot use toolkit "
                f"'{run.toolkit}' items: {', '.join(bad)}"
            )
    if endpoint_check is None:
        from fitting_room.serving.launcher import endpoint_up as endpoint_check
    work = work_dir or results_root.parent / "work"
    from fitting_room.serving.launcher import read_smoke

    active_runs: list[RunConfig] = []
    for run in campaign.runs:
        if run.is_local and run.serving_profile:
            smoke = read_smoke(work, run.serving_profile, run.harness)
            if smoke is not None and not smoke.get("passed"):
                reason = smoke.get("reason") or "failed smoke gate"
                print(f"skipping run '{run.name}': smoke gate failed ({reason})")
                continue
        active_runs.append(run)
    for run in active_runs:
        if not run.is_local:
            continue
        listen = run.local_listen
        if not endpoint_check(listen):
            hint = (
                f"run `fr serve up {run.serving_profile}` first"
                if run.serving_profile
                else "start your local model server first"
            )
            problems.append(f"run '{run.name}': local endpoint {listen} is not up ({hint})")
    if problems:
        raise ConfigError(problems)
    if not active_runs:
        return []

    with ExitStack() as leases:
        try:
            task_gpu = campaign.config.gpu.task_gpu
            podman_tasks, needs_gpu, max_vram_gb = _podman_tasks(campaign.task_dirs, task_gpu)
            check_gpu_split(campaign, root, needs_gpu)
            host_env = podman_host_env()
            store = check_storage(root.path.parent / "tasks", results_root, host_env)["FR_STORE"]
            wsl_path(work, "work")
            if needs_gpu and task_gpu is not None:
                if max_vram_gb > 0:
                    check_task_gpu(task_gpu, host_env, min_vram_gb=max_vram_gb)
                else:
                    check_task_gpu(task_gpu, host_env)
            leases.enter_context(store_lock(store, exclusive=False))
            benchmark = {
                env: ensure_environment(env, store, root.path / "repos")
                for env in sorted(set(podman_tasks.values()) - {None})
            }
            for task, env in podman_tasks.items():
                if env and (seed := benchmark[env].get("native")):
                    repo, _ = split_env(env)
                    with snapshot_lock(task / "environment", exclusive=False):
                        mounts = cache_mounts(task / "environment/repo", repo, benchmark[env])
                    for run in active_runs:
                        parent = results_root / campaign.config.name / run.name
                        validate_cache_paths(Path(seed), mounts, parent)
            podman_jobs = {
                run.name: {
                    "repo_environments": benchmark,
                    "task_gpu": task_gpu,
                    **_run_mounts(run, toolkits[run.name], store),
                }
                for run in active_runs
            }
        except (ValueError, MaterializeError, OSError) as exc:
            raise ConfigError([str(exc)]) from exc

        out_dir = campaign_output_dir(results_root, campaign.config.name, now)
        out_dir.mkdir(parents=True, exist_ok=False)
        results = []
        for run in active_runs:
            from fitting_room.arms import load_arm

            toolkit = toolkits[run.name]
            arm = load_arm(root.arms, run.arm, toolkit=toolkit)
            options = podman_jobs[run.name]
            job_dir = out_dir / run.name
            job_dir.mkdir()
            spec = specs[run.name]
            overlays = []
            if spec.needs_agent_vault_ca:
                certs = stage_certs(work)
                overlays.append(
                    write_ca_overlay(certs, job_dir / "agent-vault-ca.compose.yaml").resolve()
                )
            job_cfg = build_job_config(
                run,
                list(podman_tasks),
                campaign.config.repeats,
                out_dir.resolve(),
                spec,
                extra_compose=overlays or None,
                toolkit=toolkit,
                arm=arm,
                agent_timeout_multiplier=campaign.config.agent_timeout_multiplier,
                podman_options=options,
                n_concurrent_trials=concurrent_trials(run, campaign.config.n_concurrent_trials),
            )
            cfg_path = job_dir / JOB_CONFIG_NAME
            cfg_path.write_text(json.dumps(job_cfg, indent=2) + "\n")
            rc = invoke(cfg_path, host_env | spec.host_env)
            write_sidecars(job_dir, run, root, campaign.config.name, podman_options=options)
            results.append(JobResult(run=run, job_dir=job_dir, returncode=rc))
        return results


def trial_dirs(job_dir: Path) -> list[Path]:
    """Trial directories of a Harbor job (each holds a result.json)."""
    return sorted(p.parent for p in job_dir.glob("*/result.json"))
