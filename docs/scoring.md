# Scoring and reports

`fr score` and `fr report` turn stored trials into measured dimensions. They call no
model. For personal tasks, substantive quality and trustworthiness come from
`fr eval` (repo- and tool-trace-grounded evaluation). Legacy rubric verdicts from
`fr judge` remain supported under their own version (see [judging.md](judging.md)).

```sh
uv run fr eval run <judge-setup> results/<campaign> [more paths] [--jobs 4] [--solo-only]
uv run fr eval show results/<campaign> [more paths]
uv run fr score results/<campaign> [more paths] [--force]
uv run fr report results/<campaign> [more paths] [--out report.md]
```

`fr score` writes `scores.json` next to each trial's `result.json`. `fr report` scores
any trial that has no `scores.json` yet, then prints Markdown tables.

## Dimensions per trial

| Dimension | Source | Notes |
|---|---|---|
| Automated verifier checks | `result.json`, verifier rewards | `pass`, `fail` or `infra_error` (see `outcomes.py`), the reward, and every reward key the verifier wrote, such as `functional`, `findings_avoided` or `claims_passed`. On `judge_only` tasks this checks delivery only. |
| Agent limits | `result.json`, native logs | Agent timeouts and turn-limit hits (`claude-code`, `opencode-v2`, `codex`, `omp` `pi.txt`, `hermes` `hermes-session.jsonl`; `null` when unknown) are recorded next to verifier status. |
| Tokens | ATIF `final_metrics`, per-step metrics | Input, output, cached and reasoning tokens |
| Cost | Provider-reported `total_cost_usd`, else tokens × `configs/prices.toml` | Local models (`local/...`) cost $0. An unpriced hosted model is `unknown`, not 0. |
| Time | `result.json` phases | Whole trial, setup, agent and verifier (`started_at` recorded for chronological repeat rounds) |
| Turns | ATIF agent steps | |
| Tool calls | ATIF | Total and per tool |
| Failed tool calls | The harness's native log | Counted for OpenCode (`error`), Claude Code (`is_error`), Codex (`failed`), Oh My Pi (`pi.txt` `isError`), and Hermes (`hermes-session.jsonl` tool `error`/`exit_code != 0`). Empty/missing logs record `null` (unknown). |
| Repeated identical calls | ATIF | A call identical (tool and arguments) to the one before it. Three in a row count as two. |
| Verified before finishing | ATIF | Whether the last test-runner command came after the last file edit. It is `null` when the agent edited nothing. Recognized runners include pytest, cargo test, go test and `make test`; a task can add more with `[metadata] test_commands`. |
| Toolkit usage | ATIF plus the toolkit's `toolkit.toml` | For each item: available, calls, first step used, and its `checks` (command prefixes that must appear in order, such as `bd create` then `bd close`). Toolkit `none` records nothing. |
| Grounded evaluation (`fr eval`) | `grounded/<judge>.json` | Two decoupled read-only passes grounded against `environment/repo/` and `tool_trace.txt`: Pass 1 (Solo Absolute + Trust audit, with `verifier_evidence/` as supporting evidence) and Pass 2 (blinded Setup-vs-Baseline comparison). Records `baseline_source` (`historical` vs `solution_fallback`), `deliverable_source` (`verifier_archive` vs `trajectory_reconstructed`), and `eval_digest`. |

Values the logs cannot provide are `null`, so an unknown is never averaged in as zero.

## The report

A configuration is model × harness (version) × effort × arm × toolkit. Trials group
by configuration, not by run name, so per-task run files of the same setup merge.

- **Automated verifier checks:** tasks, trials, `Verifier pass rate` (mechanical only —
  includes delivery-only checks on `judge_only` tasks), spread across chronological
  repeat rounds (ordered by `started_at`, falling back to trial name), review findings
  avoided where reported, agent timeouts, turn limits and infrastructure errors.
- **Cost and effort:** total cost, cost per passed trial, and medians per trial of
  tokens, agent time, turns, tool calls, failed calls and repeated calls, plus the
  rate of verifying before finishing.
- **Toolkit usage**, when a toolkit was provided.
- **Grounded evaluation:** Strong/Acceptable rate, Trustworthy rate, separate
  `vs Historical (B/C/W)` and `vs Fallback ref (B/C/W)` distributions, and major-issue
  counts.
- **Infrastructure errors:** listed by trial and exception, and excluded from every
  rate above.

The header lists the task versions present. Dimensions are never combined into one score.
