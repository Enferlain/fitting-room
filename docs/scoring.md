# Scoring and reports

`fr score` and `fr report` turn stored trials into measured dimensions. They call no
model. Judged dimensions come later from `fr judge`, under their own version (see
[judging.md](judging.md)).

```sh
uv run fr score results/<campaign> [more paths] [--force]
uv run fr report results/<campaign> [more paths] [--out report.md]
```

`fr score` writes `scores.json` next to each trial's `result.json`. `fr report` scores
any trial that has no `scores.json` yet, then prints Markdown tables.

## Dimensions per trial

| Dimension | Source | Notes |
|---|---|---|
| Correctness | `result.json`, verifier rewards | `pass`, `fail` or `infra_error` (see `outcomes.py`), the reward, and every reward key the verifier wrote, such as `functional`, `findings_avoided` or `claims_passed` |
| Agent limits | `result.json` | Agent timeouts are recorded next to correctness, never instead of it. The turn limit is not tracked yet. |
| Tokens | ATIF `final_metrics`, per-step metrics | Input, output, cached and reasoning tokens |
| Cost | Provider-reported `total_cost_usd`, else tokens × `configs/prices.toml` | Local models (`local/...`) cost $0. An unpriced hosted model is `unknown`, not 0. |
| Time | `result.json` phases | Whole trial, setup, agent and verifier |
| Turns | ATIF agent steps | |
| Tool calls | ATIF | Total and per tool |
| Failed tool calls | The harness's native log | Counted only where the harness marks a failure: OpenCode `error`, Claude Code `is_error`, Codex `failed`. Other harnesses record `null` (unknown). |
| Repeated identical calls | ATIF | A call identical (tool and arguments) to the one before it. Three in a row count as two. |
| Verified before finishing | ATIF | Whether the last test-runner command came after the last file edit. It is `null` when the agent edited nothing. Recognized runners include pytest, cargo test, go test and `make test`; a task can add more with `[metadata] test_commands`. |
| Toolkit usage | ATIF plus the toolkit's `toolkit.toml` | For each item: available, calls, first step used, and its `checks` (command prefixes that must appear in order, such as `bd create` then `bd close`). Toolkit `none` records nothing. |

Values the logs cannot provide are `null`, so an unknown is never averaged in as zero.

## The report

A configuration is model × harness (version) × effort × arm × toolkit. Trials group
by configuration, not by run name, so per-task run files of the same setup merge.

- **Correctness:** tasks, trials, pass rate, the spread of the pass rate across
  repeat rounds (the k-th trial of every task forms round k), the share of review
  findings avoided where tasks report them, agent timeouts and infrastructure errors.
- **Cost and effort:** total cost, cost per passed trial, and medians per trial of
  tokens, agent time, turns, tool calls, failed calls and repeated calls, plus the
  rate of verifying before finishing.
- **Toolkit usage**, when a toolkit was provided.
- **Infrastructure errors:** listed by trial and exception, and excluded from every
  rate above.

The header lists the task versions and judge versions present. Dimensions are never
combined into one score.
