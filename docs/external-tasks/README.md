# External tasks

These are benchmark tasks built on public upstream repos, as opposed to tasks mined from our own sessions. The source material is an external research pass:
- **20 Nov 2026:** an audit scored 48 candidates, C01–C48.
- **21 Nov 2026:** a first batch of seven tasks (C02, C04, C13, C35, C37, C45, C48) was written and checked on another machine (Bubblewrap, no network).

Porting the batch into this repo's Harbor/Podman task format is the OpenSpec change [`external-task-track`](../../openspec/changes/external-task-track/), tracked by bead `fitting-room-841`.

## What's here

| File | What it is |
|---|---|
| [audit/](audit/README.md) | The full 20 November audit, the source for every candidate: batch recommendation, [candidate index](audit/INDEX.md), [six-axis scores](audit/SCORES.md), [contamination and restore controls](audit/CONTAMINATION.md), per-candidate `candidate.md`, `task-draft.md`, `author.md` and `feasibility.md`, and probe evidence |
| [audit/baseline/](audit/baseline/fitting-room-external-task-research.md) | The corrected research report behind the audit (C01–C17 baseline) |
| [batch-01/](batch-01/README.md) | The first authoring batch (21 November): summary, control results and a report per task, covering the seven tasks ported here |
| [candidates.toml](candidates.toml) | Coverage tags for C01–C48, read by `fr tasks grid` |
| [task-coverage.md](task-coverage.md) | Coverage tag fields and vocabularies, and how to read the grid report |
| [grid.py](grid.py) | The original grid script, superseded by `fr tasks grid` |
| [runtime/](runtime/) | How batch 01 was staged on the original machine: pins (`environment.lock`, `requirements-*.txt`) and the Bubblewrap runner. Reference only, since this repo runs trials under Podman. |

Batch-01 recommendation: C35, C02, C45, C37, C04, C13, C48 (all seven are ported:
see "Task layout" below). C06 and C08 are the strongest alternates. C10 and C16
were dropped; C11 and C14 were deferred.

The audit is published by the user's decision (2026-12-19). It has the same 208
files as the original archive. It describes designs and hints, such as the source
files C02's answer cites or the API C35's probe uses, but no expected answers or
verifiers. `candidates.toml` was written before that decision and leaves out two
answer-bearing notes.

## What stays out of git

Only grading material stays out: the oracles, expected answers, near-miss and
alternative solutions, and verifiers. Publishing those would spoil the tasks. It
lives in the gitignored `work/domain-tasks/`:

| Path | Contents |
|---|---|
| `archive/` | The original zips (audit, authoring, runtime staging, trials), byte for byte, plus a zip of the ported tasks' payloads |
| `private/author/<id>/` | Batch-01 grading material: oracle, alternative, near miss, expected answers, verifiers, `staging.json` digests. The reports are published in `batch-01/`. |
| `private/<id>/` | Each ported task's `tests/` and `solution/`, restored by `fr task hydrate` |
| `private/trials/<id>/` | Batch-01 trial trees, with upstream source bundled (37 MB). The port materializes them from upstream clones instead. |

`work/` has no git backup, so keep a copy of `work/domain-tasks/archive/` off this
disk. Never mount anything from `work/domain-tasks/` into a trial.

## Task layout and commands

A ported task lives in `tasks/external/<id>-<slug>/`. Git tracks its shell:
- `task.toml`, with `[metadata] source = "upstream"`, `repo`, `upstream` (the
  clone URL) and the full `commit`;
- `instruction.md` and `provenance.md`;
- `manifest.txt`, the upstream paths the trial receives (one per line; directories
  allowed);
- `visible/`, everything else the agent sees: the fixture, the answer template and
  staged edits, which override upstream files of the same path;
- `digests.sha256`, the expected SHA-256 of every snapshot file.

`tests/`, `solution/` and `environment/` are gitignored.

| Command | What it does |
|---|---|
| `fr task materialize <task>` | Archives the manifest paths at `commit` from a bare clone in `$FR_REPOS_DIR/external/<repo>`, which it makes on first use. It then overlays `visible/`, makes one fresh commit and checks every file against `digests.sha256`, naming any changed, missing or unexpected file. A commit missing from the clone triggers one fetch, then fails naming the repo and commit. |
| `fr task materialize --write-digests <task>` | Records `digests.sha256` from the snapshot instead. Use it once, after checking the files against the batch-01 `staging.json` digests. |
| `fr task hydrate <task>` | Copies `tests/` and `solution/` from `work/domain-tasks/private/<id>/` (`FR_PRIVATE_DIR` overrides). |
| `fr task leak-probe <task>` | Collects strings from the private answer files (expected, oracle, near-miss, alternative) that the public upstream source lacks. It then searches the snapshot, including `visible/`, for them and for files named like those answer files. `--strings-out` writes the strings for the skill's `leak-probe.sh`, which also checks git history. |
| `fr task validate <task> [--results-dir DIR]` | Checks `noop`, `oracle` (×5), additional variants (`alternative`, `near-miss`, `pristine`, `historical`), `tests/upstream-smoke.sh`, and `leak-probe` against `[metadata.validation]` in `task.toml`, writing `validation/<repo>/<task>/report.md`. Supports both scalar rewards and per-sub-score tables (e.g. `pristine = { behavior = 1, review = 0 }`). |

## Environments

Each external repo has `configs/repos/<repo>.toml` with `kind = "external"`. That
is a uv venv installed from a hash-pinned `requirements` file under
`configs/repos/requirements/`, with `--no-deps`. Keys:

| Key | Meaning |
|---|---|
| `python` | Pinned CPython patch version (batch 01 used 3.12.14) |
| `python_paths` | Directories under the trial's `/work/<repo>` put on `sys.path` through a `.pth` file. The code under test is never installed. |
| `packages` | Import names under test. `fr env ensure` refuses a store env in which one resolves outside the trial, namespace packages included. |
| `[benchmark.toolchains]` | Extra pinned CPython builds, mounted read-only at `/toolchain/<name>` (C37 compiles against `gil` 3.14.10 and `free` 3.14.10t) |
| `rust`, `[benchmark.vendor]` | A Rust toolchain on `PATH`, and the crates of `manifest` at `commit`, vendored with `cargo vendor --locked` and mounted at `/toolchain/vendor`. Cargo runs offline with a private `CARGO_HOME`. (C04) |

A task without `upstream` and `commit`, and with no manifest paths, is built from
`visible/` alone. C35 is one: author-written code over a pinned library.

Claim-graded tasks copy `src/fitting_room/tasks/claims.py` into their private
`tests/`. It writes `claims.json` (`passed`, `total`, `threshold`, `failed`),
`reward.json` and `reward.txt`. The threshold defaults to every claim. A task can
lower it with `[verifier.env] CLAIM_THRESHOLD`. Missing, malformed or symlinked
answers score 0.

`[metadata] leak_allow` lists strings that `fr task leak-probe` should not report
because the agent is meant to see them. Examples are the options of a
multiple-choice field in the answer template, or inputs the fixture defines that
the answer reports back.
