"""`fr` command-line entry point."""

from pathlib import Path

import typer

from fitting_room.config import DEFAULT_LOCAL_LISTEN, ConfigError, ConfigRoot, load_campaign

app = typer.Typer(
    help="fitting-room: benchmark models x harnesses on your own repo work.",
    no_args_is_help=True,
)


@app.callback()
def main() -> None:
    """fitting-room: benchmark models x harnesses on your own repo work."""


@app.command()
def version() -> None:
    """Print the fitting-room version."""
    from fitting_room import __version__

    typer.echo(__version__)


@app.command()
def run(
    campaign: str = typer.Argument(..., help="Campaign name (configs/campaigns/<name>.toml)"),
    repo_root: Path = typer.Option(Path("."), help="fitting-room repo root"),
    results: Path = typer.Option(Path("results"), help="Where campaign results go"),
) -> None:
    """Validate a campaign and run every configuration in it through Harbor."""
    from fitting_room.outcomes import classify_trial_dir, tally
    from fitting_room.runner import run_campaign, trial_dirs

    root = ConfigRoot(repo_root / "configs")
    try:
        camp = load_campaign(campaign, root, repo_root)
        jobs = run_campaign(camp, repo_root / results, root)
    except ConfigError as err:
        typer.echo(f"Refusing to start campaign '{campaign}':\n{err}", err=True)
        raise typer.Exit(2) from None
    for job in jobs:
        t = tally([classify_trial_dir(d) for d in trial_dirs(job.job_dir)])
        rate = "n/a" if t.pass_rate is None else f"{t.pass_rate:.0%}"
        typer.echo(
            f"{job.run.name}: {t.passed} passed, {t.failed} failed, "
            f"{t.infra_errors} infrastructure errors (pass rate {rate}), "
            f"{t.agent_timeouts} agent timeouts -> {job.job_dir}"
        )
    if any(j.returncode != 0 for j in jobs):
        raise typer.Exit(1)


@app.command()
def mine(
    repo: list[str] = typer.Option([], help="Repo name to include (repeatable; default all)"),
    out: Path = typer.Option(Path("work/mining"), help="Output directory (gitignored)"),
) -> None:
    """Mine local agent session histories into reviewable task candidates."""
    from fitting_room.miner.pipeline import mine as run_mine

    stats = run_mine(repo, out)
    for key, value in stats.items():
        typer.echo(f"{key}: {value}")
    typer.echo(f"wrote {out / 'candidates.md'} and {out / 'candidates.jsonl'}")


@app.command()
def classify(
    limit: int = typer.Option(None, help="Label at most this many follow-ups (pilot runs)"),
    out: Path = typer.Option(Path("work/mining"), help="Mining output directory"),
    parallel: int = typer.Option(1, help="Concurrent GLM calls (mind the plan's rate limits)"),
    quota_cap: int = typer.Option(
        None, help="Optional: pause when the 5-hour GLM window reaches this % (off by default)"
    ),
) -> None:
    """Label mined follow-ups with GLM (model_error, misunderstanding, ...); cached.

    Uses GLM 5.3 Flash with thinking on, through Agent Vault (placeholder key).
    Re-run `fr mine` afterwards to rank candidates by model errors.
    """
    from fitting_room.miner.classify import classify as run_classify

    stats = run_classify(
        out / "candidates.jsonl",
        out / "followup-labels.jsonl",
        limit=limit,
        parallel=parallel,
        quota_cap=quota_cap,
    )
    typer.echo(stats)


@app.command()
def reviews(
    repo: list[str] = typer.Option([], help="Repo name to include (repeatable; default all)"),
    out: Path = typer.Option(Path("work/mining/reviews.jsonl"), help="Output file"),
) -> None:
    """Extract review passes from review-mcp, Claude and Oh My Pi."""
    from fitting_room.miner.reviews import write_reviews

    for key, value in write_reviews(out, repo or None).items():
        typer.echo(f"{key}: {value}")


@app.command("label-reviews")
def label_reviews_cmd(
    limit: int = typer.Option(None, help="Label at most this many reviews (pilot runs)"),
    parallel: int = typer.Option(1, help="Concurrent GLM calls"),
    quota_cap: int = typer.Option(
        None, help="Optional: pause when the 5-hour GLM window reaches this % (off by default)"
    ),
    mining: Path = typer.Option(Path("work/mining"), help="Mining output directory"),
) -> None:
    """Label extracted reviews with GLM: real_bug_fixed, false_positive, ...; cached."""
    from fitting_room.miner.review_labels import label_reviews

    stats = label_reviews(
        mining / "reviews.jsonl",
        mining / "review-labels.jsonl",
        limit=limit,
        parallel=parallel,
        quota_cap=quota_cap,
    )
    typer.echo(stats)


@app.command()
def triage(
    per_big_repo: int = typer.Option(200, help="Episodes sampled from each large repo"),
    parallel: int = typer.Option(2, help="Concurrent GLM calls (keep total <= 2)"),
    mining: Path = typer.Option(Path("work/mining"), help="Mining output directory"),
) -> None:
    """Triage mined episodes as task material with GLM (task statement, work type, size,
    grading, GPU, verdict); cached in triage.jsonl."""
    from fitting_room.miner.triage import triage as run_triage

    stats = run_triage(
        mining / "candidates.jsonl", mining / "triage.jsonl",
        per_big_repo=per_big_repo, parallel=parallel,
    )  # fmt: skip
    typer.echo(stats)


calibrate_app = typer.Typer(help="Blind human check of GLM follow-up labels.")
app.add_typer(calibrate_app, name="calibrate")


@calibrate_app.command("sample")
def calibrate_sample(
    mining: Path = typer.Option(Path("work/mining"), help="Mining output directory"),
) -> None:
    """Write work/mining/calibration/check.md (blind) and key.jsonl."""
    from fitting_room.miner.calibrate import write_sample

    out = mining / "calibration"
    stats = write_sample(mining / "candidates.jsonl", mining / "followup-labels.jsonl", out)
    typer.echo(f"{stats['items']} items -> {out / 'check.md'} (available: {stats['available']})")


@calibrate_app.command("score")
def calibrate_score(
    mining: Path = typer.Option(Path("work/mining"), help="Mining output directory"),
    current: bool = typer.Option(
        False, help="Score against the current prompt version's labels for the same items"
    ),
) -> None:
    """Compare your answers in check.md with GLM's labels."""
    from fitting_room.miner.calibrate import relabel_key, score

    override = None
    if current:
        override = relabel_key(
            mining / "calibration",
            mining / "candidates.jsonl",
            mining / "followup-labels.jsonl",
        )
    s = score(mining / "calibration", override)

    def pct(x):
        return "n/a" if x is None else f"{x:.0%}"

    typer.echo(f"answered {s.answered} (unclear {s.unclear}), unanswered {s.unanswered}")
    typer.echo(f"GLM 'agent fell short' precision: {pct(s.model_error_precision)}")
    typer.echo(f"errors GLM missed: {s.missed_errors}")
    kappa = "n/a" if s.kappa is None else f"{s.kappa:.2f}"
    typer.echo(f"agreement: {pct(s.agreement)}, kappa: {kappa} (bar: >=80%, >=0.6)")
    for d in s.disagreements:
        typer.echo(f"  item {d['item']}: you={d['you']} glm={d['glm']} ({d['why']})")


task_app = typer.Typer(help="Task authoring helpers.")
app.add_typer(task_app, name="task")


@task_app.command("materialize")
def task_materialize(
    task_dir: Path = typer.Argument(..., help="Task directory (contains task.toml)"),
    write_digests: bool = typer.Option(
        False,
        help="Upstream tasks: record digests.sha256 from this snapshot instead of checking it",
    ),
) -> None:
    """Write environment/repo/ as `git archive` of [metadata] repo at start_commit.

    Upstream tasks (`source = "upstream"`) archive manifest.txt's paths from a bare clone
    under $FR_REPOS_DIR/external, overlay visible/ and check digests.sha256.
    """
    from fitting_room.tasks.materialize import MaterializeError, materialize

    try:
        m = materialize(task_dir, write_digests=write_digests)
    except MaterializeError as err:
        typer.echo(f"error: {err}", err=True)
        raise typer.Exit(1) from None
    typer.echo(f"{m.repo}@{m.commit[:12]}: {m.files} files -> {m.dest}")
    if m.excluded:
        typer.echo(f"excluded by configs/repos/{m.repo}.toml: {m.excluded} files")
    if m.stripped:
        typer.echo(f"stripped: {', '.join(m.stripped)}")
    if m.submodules:
        typer.echo("warning: repo has submodules; their contents are not in the snapshot")


@app.command()
def score(
    paths: list[Path] = typer.Argument(..., help="Results directories (campaign, job or trial)"),
    force: bool = typer.Option(False, help="Recompute scores.json even if present"),
) -> None:
    """Write scores.json (measured dimensions) into every trial under PATHS."""
    from fitting_room.scoring.trial import trial_dirs, write_scores

    trials = trial_dirs(paths)
    for trial in trials:
        write_scores(trial, force=force)
    typer.echo(f"scored {len(trials)} trials")


@app.command()
def report(
    paths: list[Path] = typer.Argument(..., help="Results directories to report on"),
    out: Path = typer.Option(None, help="Write the Markdown report here instead of stdout"),
) -> None:
    """Per-configuration, per-dimension tables over scored trials (scores missing ones)."""
    import json

    from fitting_room.scoring.report import render
    from fitting_room.scoring.trial import trial_dirs, write_scores

    scores = []
    for trial in trial_dirs(paths):
        score = dict(write_scores(trial))
        score["judged"] = [json.loads(p.read_text()) for p in sorted(trial.glob("judge/*.json"))]
        scores.append(score)
    if not scores:
        typer.echo("no trials found", err=True)
        raise typer.Exit(1)
    calibrated = {}
    for record in sorted(Path("work/judge-calibration").glob("*.json")):
        data = json.loads(record.read_text())
        calibrated[f"{data['setup']}+{data['digest']}"] = bool(data.get("passed"))
    text = render(scores, calibrated)
    if out:
        out.write_text(text)
        typer.echo(f"wrote {out} ({len(scores)} trials)")
    else:
        typer.echo(text)


judge_app = typer.Typer(help="Rubric verdicts with a swappable judge (docs/judging.md).")
app.add_typer(judge_app, name="judge")


@judge_app.command("run")
def judge_run(
    setup: str = typer.Argument(..., help="Judge setup: configs/judges/<setup>.toml or a path"),
    paths: list[Path] = typer.Argument(..., help="Results directories"),
    force: bool = typer.Option(False, help="Judge again even if a verdict exists"),
) -> None:
    """Judge every trial under PATHS whose task has a rubric (judge/<setup id>.json)."""
    from fitting_room.scoring.judge import JudgeError, judge_trial, load_setup
    from fitting_room.scoring.trial import trial_dirs

    try:
        chosen = load_setup(setup)
        judged = 0
        for trial in trial_dirs(paths):
            try:
                verdict = judge_trial(chosen, trial, force=force)
            except JudgeError as err:  # e.g. every judge shares the agent's family
                typer.echo(f"{trial.name}: not judged ({err})")
                continue
            if verdict:
                judged += 1
                typer.echo(f"{trial.name}: {verdict['yes']}/{verdict['counted']} yes"
                           f" ({verdict['split']} split) [{verdict['judge_version']}]")  # fmt: skip
    except JudgeError as err:
        typer.echo(f"error: {err}", err=True)
        raise typer.Exit(1) from None
    typer.echo(f"judged {judged} trials with {chosen.id}")


@judge_app.command("cases")
def judge_cases(
    out: Path = typer.Argument(..., help="Where to write the cases (keep it under work/)"),
    paths: list[Path] = typer.Argument(..., help="Results with oracle runs of rubric tasks"),
) -> None:
    """Build known-answer cases from oracle trials (reference = yes on every item)."""
    from fitting_room.scoring.judge import reference_cases
    from fitting_room.scoring.trial import trial_dirs

    typer.echo(f"wrote {reference_cases(trial_dirs(paths), out)} reference cases to {out}")


@judge_app.command("calibrate")
def judge_calibrate(
    setup: str = typer.Argument(..., help="Judge setup: configs/judges/<setup>.toml or a path"),
    cases: list[Path] = typer.Argument(
        ..., help="One or more directories of known-answer cases (<case>/case.toml)"
    ),
    threshold: float = typer.Option(0.8, help="Agreement needed to pass"),
    jobs: int = typer.Option(4, help="Cases judged at a time"),
) -> None:
    """Check a judge setup against known answers; records work/judge-calibration/."""
    import json

    from fitting_room.scoring.judge import JudgeError, calibrate, load_setup

    try:
        chosen = load_setup(setup)
        record = calibrate(chosen, cases, threshold=threshold, jobs=jobs)
    except JudgeError as err:
        typer.echo(f"error: {err}", err=True)
        raise typer.Exit(1) from None
    out = Path("work/judge-calibration") / f"{chosen.id}-{chosen.digest}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=1) + "\n")
    for row in record["cases"]:
        if row.get("skipped"):
            typer.echo(f"{row['case']}: skipped ({row['skipped']})")
        else:
            typer.echo(f"{row['case']}: agreement {row['agreement']} mismatched {row['mismatched']}")
    outcome = "passed" if record["passed"] else "not passed"
    typer.echo(f"{chosen.id}: agreement {record['agreement']} -> {outcome} ({out})")


@judge_app.command("show")
def judge_show(
    paths: list[Path] = typer.Argument(..., help="Trial or result directories to inspect"),
    setup: str | None = typer.Option(None, help="Only show verdicts from this setup id"),
) -> None:
    """Print saved rubric verdicts, quotes and judge comments in readable form."""
    import json

    from fitting_room.scoring.trial import trial_dirs

    shown = 0
    for trial in trial_dirs(paths):
        files = sorted((trial / "judge").glob(f"{setup}.json" if setup else "*.json"))
        for path in files:
            data = json.loads(path.read_text())
            typer.echo(
                f"\n=== {trial.name} [{data['judge_version']}] "
                f"{data['yes']}/{data['counted']} yes ({data['split']} split) ==="
            )
            raw = data.get("raw") or {}
            for num, item in data.get("items", {}).items():
                typer.echo(f"  {num}. {item['verdict'].upper()} — {item['question']}")
                if item.get("reasons"):
                    typer.echo(f"     reason: {'; '.join(f'{k}: {v}' for k, v in item['reasons'].items())}")
                for judge_name, replies in raw.items():
                    entry = replies.get(num) or {}
                    if entry.get("quote"):
                        typer.echo(f"     [{judge_name}] quote: {entry['quote']}")
                    if entry.get("note"):
                        typer.echo(f"     [{judge_name}] note: {entry['note']}")
            shown += 1
    if not shown:
        typer.echo("no saved judge verdicts found", err=True)
        raise typer.Exit(1)


@task_app.command("hydrate")
def task_hydrate(
    task_dir: Path = typer.Argument(..., help="External task directory (<id>-<slug>)"),
) -> None:
    """Restore an external task's private tests/ and solution/ from work/domain-tasks/private."""
    from fitting_room.tasks.hydrate import HydrateError, hydrate, private_root, task_id

    try:
        copied = hydrate(task_dir)
    except HydrateError as err:
        typer.echo(f"error: {err}", err=True)
        raise typer.Exit(1) from None
    source = private_root() / task_id(task_dir)
    typer.echo(f"{task_dir}: restored {', '.join(copied)} from {source}")


@task_app.command("leak-probe")
def task_leak_probe(
    task_dir: Path = typer.Argument(..., help="Materialized, hydrated external task"),
    strings_out: Path = typer.Option(
        None, help="Also write the private-only strings here (input for the skill's leak-probe.sh)"
    ),
) -> None:
    """Search an external task's snapshot for strings only its private answers contain."""
    from fitting_room.tasks.leaks import probe

    report = probe(task_dir)
    if strings_out is not None:
        strings_out.write_text("".join(s + "\n" for s in report.strings))
    typer.echo(f"{len(report.strings)} private-only strings checked")
    for name in report.name_hits:
        typer.echo(f"leak: {name} has the name of a private answer file")
    for name, hits in report.string_hits.items():
        typer.echo(f"leak: {name} contains {', '.join(repr(h) for h in hits[:5])}")
    if not report.clean:
        raise typer.Exit(1)
    typer.echo("clean")


@task_app.command("validate")
def task_validate(
    task_dir: Path = typer.Argument(..., help="Task directory (contains task.toml)"),
    report: Path = typer.Option(None, help="Output report.md path"),
    oracle_repeats: int = typer.Option(5, "--oracle-repeats", help="Oracle control repeats"),
    results_dir: Path = typer.Option(None, help="Existing Harbor results dir holding control trials"),
) -> None:
    """Validate task control outcomes (noop, oracle x5, variants, smoke, leak probe)."""
    import json

    from fitting_room.tasks.validate import ControlOutcome, validate_task

    def _from_results(tdir: Path, variant: str) -> ControlOutcome:
        if results_dir is None or not results_dir.is_dir():
            return ControlOutcome(
                reward=None,
                detail="pass --results-dir with recorded control trials to evaluate",
            )
        candidates = sorted(
            p.parent
            for p in results_dir.rglob("result.json")
            if p.parent.parent.name in {variant, f"test-{variant}"}
            and p.parent.name.startswith(f"{tdir.name}__")
        )
        if not candidates:
            return ControlOutcome(reward=None, detail=f"no {variant} trial found under {results_dir}")
        trial = candidates[-1]
        data = json.loads((trial / "result.json").read_text(encoding="utf-8"))
        rewards = ((data.get("verifier_result") or {}).get("rewards")) or {}
        sub = {k: float(v) for k, v in rewards.items() if isinstance(v, int | float) and k != "reward"}
        scores_file = trial / "verifier/scores.json"
        if scores_file.is_file():
            try:
                raw_scores = json.loads(scores_file.read_text(encoding="utf-8"))
                for k, v in raw_scores.items():
                    if isinstance(v, int | float):
                        sub[k] = float(v)
            except ValueError:
                pass
        reward = float(rewards["reward"]) if isinstance(rewards.get("reward"), int | float) else None
        return ControlOutcome(reward=reward, sub_scores=sub, detail=trial.name)

    out_path = report or (Path("validation") / task_dir.parent.name / task_dir.name / "report.md")
    rep = validate_task(task_dir, runner=_from_results, oracle_repeats=oracle_repeats, report_path=out_path)
    typer.echo(rep.to_markdown(), nl=False)
    typer.echo(f"report: {out_path}")
    if not rep.passed:
        raise typer.Exit(1)


@task_app.command("check")
def task_check(
    task_dir: Path = typer.Argument(..., help="Task directory (contains task.toml)"),
    run: str = typer.Option(
        "cc-glm53flash-high-authoring", help="Run configuration for the reviewer agent"
    ),
    rubric: Path = typer.Option(None, help="Rubric file (default: Harbor's built-in rubric)"),
    repo_root: Path = typer.Option(Path("."), help="fitting-room repo root"),
) -> None:
    """Run Harbor's task quality rubric through fitting-room's Podman trial path."""
    from fitting_room.config import ConfigError
    from fitting_room.tasks.check import CheckError, check_task

    try:
        out = check_task(task_dir, run, repo_root, rubric_path=rubric)
    except (CheckError, ConfigError) as err:
        typer.echo(f"error: {err}", err=True)
        raise typer.Exit(2) from None
    if out.error:
        typer.echo(f"{out.task}: check failed: {out.error}", err=True)
        typer.echo(f"report: {out.report_path}")
        raise typer.Exit(1)
    for name, check in (out.checks or {}).items():
        typer.echo(f"{check['outcome']:>14}  {name}: {check['explanation']}")
    fails = sum(c["outcome"] == "fail" for c in (out.checks or {}).values())
    typer.echo(f"{fails} failing criteria; report: {out.report_path}")


tasks_app = typer.Typer(help="Reports over the whole task tree.")
app.add_typer(tasks_app, name="tasks")


@tasks_app.command("grid")
def tasks_grid(
    min_internal: int = typer.Option(
        1, "--min", help="Internal tasks needed before a cell stops counting as thin"
    ),
    tasks_dir: Path = typer.Option(Path("tasks"), help="Task tree to read"),
    register: Path = typer.Option(
        Path("docs/external-tasks/candidates.toml"), help="Candidate register"
    ),
) -> None:
    """Print the pattern x domain coverage grid, thin cells and marginals."""
    from fitting_room.tasks.coverage import collect, report

    cov = collect(tasks_dir, register)
    for warning in cov.warnings:
        typer.echo(f"warning: {warning}", err=True)
    for tid, missing in cov.skipped:
        typer.echo(f"warning: {tid} missing {missing}; skipped", err=True)
    typer.echo(report(cov, min_internal), nl=False)


env_app = typer.Typer(help="Provision and inspect canonical repo environments.")
app.add_typer(env_app, name="env")

store_app = typer.Typer(help="Manage the benchmark store.")
app.add_typer(store_app, name="store")


harness_app = typer.Typer(help="Provision pinned harness installations.")
app.add_typer(harness_app, name="harness")


@harness_app.command("ensure")
def harness_ensure(name: str, version: str) -> None:
    """Install a harness once in the benchmark store."""
    from fitting_room.harness_store import ensure_harness
    from fitting_room.store import store_path

    try:
        path = ensure_harness(name, version, store_path())
    except (OSError, ValueError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from None
    typer.echo(path)


@env_app.command("ensure")
def env_ensure(
    repo: str,
    repo_root: Path = typer.Option(Path("."), help="fitting-room repo root"),
    offline: bool = typer.Option(False, help="Use cached inputs without downloading"),
) -> None:
    """Provision the environment pinned in configs/repos/<repo>.toml."""
    import json

    from fitting_room.bench_native import ensure_environment
    from fitting_room.store import store_path
    from fitting_room.tasks.materialize import MaterializeError

    try:
        manifest = ensure_environment(
            repo, store_path(), repo_root / "configs/repos", offline=offline
        )
    except (OSError, ValueError, MaterializeError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from None
    typer.echo(json.dumps(manifest, indent=2))


@env_app.command("check")
def env_check(
    task: Path,
    repo_root: Path = typer.Option(Path("."), help="fitting-room repo root"),
) -> None:
    """Report historical lock differences without changing the store."""
    import json

    from fitting_room.bench_env import check_task
    from fitting_room.tasks.materialize import MaterializeError

    try:
        diagnostic = check_task(task, repo_root / "configs/repos")
    except (OSError, ValueError, MaterializeError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from None
    typer.echo(json.dumps(diagnostic, indent=2))


@store_app.command("gc")
def store_gc(
    repo_root: Path = typer.Option(Path("."), help="fitting-room repo root"),
    apply: bool = typer.Option(False, "--apply", help="Remove the listed entries"),
) -> None:
    """Preview obsolete environments and unused harness or toolkit installs."""
    from fitting_room.store import store_path
    from fitting_room.store_gc import collect_store
    from fitting_room.tasks.materialize import MaterializeError

    try:
        paths = collect_store(store_path(), ConfigRoot(repo_root / "configs"), apply=apply)
    except (OSError, ValueError, ConfigError, MaterializeError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from None
    for path in paths:
        typer.echo(f"{'removed' if apply else 'unused'} {path}")
    if not paths:
        typer.echo("No unused entries found")


@app.command()
def doctor(
    repo_root: Path = typer.Option(Path("."), help="fitting-room repo root"),
    results: Path = typer.Option(Path("results"), help="Campaign results directory"),
) -> None:
    """Check rootless Podman and benchmark storage locations."""
    from fitting_room.podman_host import check_storage, podman_host_env
    from fitting_room.store import check_uv_filesystem, store_path, uv_cache

    try:
        check_uv_filesystem(store_path(), uv_cache())
        paths = check_storage(repo_root / "tasks", repo_root / results, podman_host_env())
    except (OSError, ValueError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(2) from None
    for label, path in paths.items():
        typer.echo(f"{label} = {path}")


serve_app = typer.Typer(help="Start/stop benchmark serving profiles (local models).")
app.add_typer(serve_app, name="serve")


@serve_app.command("up")
def serve_up_cmd(
    profile: str,
    repo_root: Path = typer.Option(Path("."), help="fitting-room repo root"),
    listen: str = typer.Option(DEFAULT_LOCAL_LISTEN, help="host:port for llama-swap"),
) -> None:
    """Launch configs/serving/<profile>.yaml on its own port."""
    from fitting_room.serving.launcher import serve_up

    state = serve_up(profile, repo_root / "configs", repo_root / "work", listen)
    typer.echo(f"{profile} up on http://{state.listen} (windows pid {state.windows_pid})")


@serve_app.command("down")
def serve_down_cmd(
    profile: str, repo_root: Path = typer.Option(Path("."), help="fitting-room repo root")
) -> None:
    """Stop a profile started with `fr serve up`."""
    from fitting_room.serving.launcher import serve_down

    typer.echo(f"{profile} stopped" if serve_down(profile, repo_root / "work") else "not up")


@serve_app.command("smoke")
def serve_smoke_cmd(
    profile: str,
    harness: str = typer.Argument(..., help="Harness to test (codex, opencode, hermes, ...)"),
    model: str | None = typer.Option(None, help="Model id (defaults to first model in profile)"),
    version: str | None = typer.Option(None, help="Pinned harness version"),
    effort: str = typer.Option("medium", help="Reasoning effort"),
    listen: str = typer.Option(DEFAULT_LOCAL_LISTEN, help="host:port for the serving profile"),
    repo_root: Path = typer.Option(Path("."), help="fitting-room repo root"),
    results: Path = typer.Option(Path("results"), help="Results root"),
) -> None:
    """Run spikes/hello through one (profile, harness) pair and record the smoke gate."""
    import re

    from fitting_room.config import Campaign, CampaignConfig, ConfigRoot, RunConfig, TaskSelector
    from fitting_room.outcomes import Status, classify
    from fitting_room.runner import run_campaign
    from fitting_room.serving.launcher import endpoint_up, write_smoke

    cfg_root = ConfigRoot(repo_root / "configs")
    cfg_path = cfg_root.serving / f"{profile}.yaml"
    if not cfg_path.is_file():
        typer.echo(f"error: no serving profile {cfg_path}", err=True)
        raise typer.Exit(1)
    if not endpoint_up(listen):
        write_smoke(repo_root / "work", profile, harness, passed=False,
                    reason=f"endpoint {listen} not up")  # fmt: skip
        typer.echo(f"{profile} + {harness}: FAIL (endpoint {listen} not up)", err=True)
        raise typer.Exit(1)
    if not model:
        match = re.search(r'^\s+"?([^":\s]+)"?:\s*$', cfg_path.read_text(), re.MULTILINE)
        model_block = re.search(r"^models:\s*\n\s+\"?([^\":\s]+)\"?:", cfg_path.read_text(), re.M)
        model = model_block.group(1) if model_block else (match.group(1) if match else None)
    if not model:
        typer.echo("error: could not infer model from profile; pass --model", err=True)
        raise typer.Exit(1)
    if not version:
        # Reuse the first matching run config's pinned version if present.
        import tomllib

        for p in sorted(cfg_root.runs.glob("*.toml")):
            raw = tomllib.loads(p.read_text())
            if raw.get("harness") == harness and raw.get("harness_version"):
                version = raw["harness_version"]
                break
    if not version:
        typer.echo(f"error: no pinned version found for {harness}; pass --version", err=True)
        raise typer.Exit(1)
    run = RunConfig(
        name=f"smoke-{profile}-{harness}",
        harness=harness,  # type: ignore[arg-type]
        harness_version=version,
        model=model if "/" in model else f"local/{model}",
        effort=effort,
        serving_profile=profile,
    )
    campaign = Campaign(
        config=CampaignConfig(
            name=f"serve-smoke-{profile}-{harness}",
            runs=[run.name],
            repeats=1,
            n_concurrent_trials=1,
            tasks=TaskSelector(include=["spikes/hello"]),
        ),
        runs=[run],
        task_dirs=[repo_root / "spikes/hello"],
    )
    try:
        jobs = run_campaign(campaign, results, cfg_root, work_dir=repo_root / "work")
    except Exception as exc:
        write_smoke(repo_root / "work", profile, harness, passed=False, reason=str(exc))
        typer.echo(f"{profile} + {harness}: FAIL ({exc})", err=True)
        raise typer.Exit(1) from None
    import json

    trial_results = list(jobs[0].job_dir.glob("*/result.json")) if jobs else []
    outcome = classify(json.loads(trial_results[0].read_text())) if trial_results else None
    passed = outcome is not None and outcome.status == Status.PASS
    reason = "" if passed else (outcome.exception_type or outcome.status.value if outcome else "no trial")
    path = write_smoke(repo_root / "work", profile, harness, passed=passed, reason=reason)
    typer.echo(f"{profile} + {harness}: {'PASS' if passed else f'FAIL ({reason})'} ({path})")
    if not passed:
        raise typer.Exit(1)


eval_app = typer.Typer(help="Repo- and trace-grounded evaluation for personal tasks.")
app.add_typer(eval_app, name="eval")


@eval_app.command("run")
def eval_run(
    setup: str = typer.Argument(..., help="Judge setup name or TOML path (e.g. gemini-helium-medium)"),
    paths: list[Path] = typer.Argument(..., help="Trial directories or run/campaign directories"),
    tasks_root: Path = typer.Option(Path("tasks"), help="Tasks root directory"),
    jobs: int = typer.Option(4, "--jobs", "-j", help="Parallel evaluation workers"),
    solo_only: bool = typer.Option(False, "--solo-only", help="Run only Pass 1 (Solo Absolute + Trust audit)"),
    force: bool = typer.Option(False, "--force", help="Re-evaluate even if matching grounded verdict exists"),
) -> None:
    """Run decoupled repo- and trace-grounded evaluation on stored trials."""
    import json

    from fitting_room.scoring.grounded import discover_trials, evaluate_trials, format_grounded_record

    trials = discover_trials(paths)
    if not trials:
        typer.echo("error: no trials found under the supplied paths", err=True)
        raise typer.Exit(1)
    typer.echo(f"Evaluating {len(trials)} trial(s) with {setup} (jobs={jobs}, solo_only={solo_only})...")
    results = evaluate_trials(
        setup, trials, tasks_root, jobs=jobs, solo_only=solo_only, force=force
    )
    failures = 0
    for trial, out_path, err in results:
        if err or out_path is None:
            failures += 1
            typer.echo(f"FAIL {trial.name}: {err}", err=True)
            continue
        rec = json.loads(out_path.read_text(encoding="utf-8"))
        typer.echo(format_grounded_record(rec))
    if failures:
        typer.echo(f"{failures}/{len(trials)} trial(s) failed evaluation", err=True)
        raise typer.Exit(1)


@eval_app.command("show")
def eval_show(
    paths: list[Path] = typer.Argument(..., help="Grounded JSON files, trial dirs, or campaign dirs"),
    judge: str = typer.Option("", "--judge", help="Filter to a specific judge name"),
) -> None:
    """Show saved repo- and trace-grounded evaluation verdicts."""
    import json

    from fitting_room.scoring.grounded import format_grounded_record

    files: list[Path] = []
    for p in paths:
        if p.is_file() and p.suffix == ".json":
            files.append(p)
        elif p.is_dir():
            for g in sorted(p.rglob("grounded/*.json")):
                if not judge or g.stem == judge:
                    files.append(g)
    if not files:
        typer.echo("No grounded evaluation files found.")
        return
    for f in files:
        rec = json.loads(f.read_text(encoding="utf-8"))
        typer.echo(format_grounded_record(rec))


if __name__ == "__main__":
    app()
