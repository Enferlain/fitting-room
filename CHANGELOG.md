# Changelog

Landed progress, newest first. Planning and task status live under `openspec/changes/`.

## 2026-12-23

- Authored, Podman-validated, and independently reviewed four CPU-only Batch 02
  external tasks (`C06`, `C07`, `C08`, `C36`; 41/41 control trials with 0 infra
  errors, all leak probes clean; reports in `validation/external/*/report.md`):
  - **`C06` `pytest-xdist-worksteal`** (`fitting-room-841.4`): clean upstream
    `src/` + offline `_version.py` stub, 3-branch fixture (prefetch race, full
    steal, donor crash) + stale `worksteal.py` docstring trap (`testreport` vs
    `runtest_protocol_complete`). `noop` `0/29`, `oracle` ×5 `29/29`,
    `alternative` `29/29`, `near-miss` `27/29`, `upstream-smoke` (`pytest -n 2
    --dist worksteal`) `29/29`.
  - **`C07` `pluggy-entrypoint-review`** (`fitting-room-841.8`): fills thin cell
    `build-tooling / review`; mutated `_manager.py` with independent canonical
    name and zero-hook cleanup defects and two preserved dismissed reports.
    Separate `behavior` / `review` sub-scores: `noop` `0 / 0`, `oracle` ×5
    `1 / 8`, `alternative` `1 / 8`, `near-miss` `0 / 8`, `pristine` `1 / 0`,
    `historical` (`4d6b10d2`) `0 / 0`, `upstream-smoke` `1 / 8`.
  - **`C08` `ninja-restat-buildlog`** (`fitting-room-841.5`): clean upstream
    source bootstrapped in-container with GCC/G++ (no prebuilt binary), 4-phase
    mixed-output `restat` fixture. `noop` `0/13`, `oracle` ×5 `13/13`,
    `alternative` (live bootstrap + `fixture.py`) `13/13`, `near-miss` `10/13`.
  - **`C36` `pytorch-inductor-burst`** (`fitting-room-841.6`): visible-only
    fixture reusing pinned PyTorch `2.15.0+cpu` (`requirements/c35.txt`) with
    private temp `TORCH_COMPILE_DEBUG_DIR` / `TORCHINDUCTOR_CACHE_DIR`. `noop`
    `0/45`, `oracle` ×5 `45/45`, `alternative` (live Dynamo/Inductor C++
    compile + full `output_code.py`) `45/45`, `near-miss` `39/45`.
  - Medium-reasoning reviews (`Gemini Helium (Medium)`) surfaced and fixed a
    `[CRITICAL]` schema ambiguity in `C36` (`cpp_kernel_prefix` suffix rule +
    full `output_code.py` output), outcome narration in `C08`, weak distractors
    in `C08`/`C36`, queue-order clarification in `C06`, and `_name2dist` hint in
    `C07`. Also noted `C09` `egg` @ `73975c98` has no committed `Cargo.lock`
    (`fitting-room-841.7`).

## 2026-12-22

- Accepted all 7 ported external batch-01 tasks (`C02`, `C04`, `C13`, `C35`,
  `C37`, `C45`, `C48`) as `status = "active"` (`external-task-track` `7.2` in
  `openspec/changes/external-task-track/tasks.md`): 0 infra errors across 21
  `strata/qwen4` trials (`opencode`, `codex`, `hermes`). `C13`, `C04`, `C37`
  discriminate well; `C45` catches early bailouts (`codex` `<tool_call>` leak);
  `C02`, `C35` (post-fix), and `C48` are clean floor checks saturated at 3/3 on
  `strata/qwen4`. `7.1` remains local-only ×1 repeat (GLM out of usage).
- Completed `queue-strided-gpu` (`strided-output-disjointness__M9GHxf2`,
  `codex-qwen4-stock`, RTX 3080 UUID, 1h cap) — **the last untried active task**
  (all 49 active personal + 7 external batch-01 tasks now have at least one
  `strata/qwen4` trial):
  - **Automated verifier:** `reward = 1.0`, `functional = 1.0` (`PASS` native
    build, SwiGLU/cat/bridge strided disjoint outputs, 12/12 runtime suite
    preserved, confined strided stores accepted).
  - **Hidden finding:** `findings = 0.0` (0/1 avoided) — failed
    `test_unconfined_stores_over_disjoint_views_refused` (`flat_refused = None`,
    `shift_refused = None`): store expressions were not checked to stay
    confined to their views before trusting disjointness.
  - **Effort & harness notes:** `20.9m` agent time (`23m 33s` total), `113`
    turns, `149` tool calls (`11` failed, `0` repeated), `16,564,342` input /
    `148,336` output tokens, `Verified before finishing = 100%`. Hit a Codex
    `NonZeroAgentExitCodeError` on turn 113 (`remote compaction v2 expected
    exactly one compaction output item, got 0 from 2 output items`) after
    finishing its work. Also confirmed WSL2 `/dev/dxg` soft-isolation caveat:
    the agent ran `CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0`,
    overriding the container's RTX 3080 UUID onto GPU 0 (RTX 3090).

## 2026-12-21

- Fixed `C35-pytorch-rowselect-op` verifier mock brittleness (gitignored
  `tasks/external/C35-pytorch-rowselect-op/tests/verify.py`, synced to
  `validation/.../controls/*/tests/verify.py`):
  - All three `strata/qwen4` harnesses (`opencode`, `codex`, `hermes`) had
    failed the original `patch.object(kernel, "select_rows")` assertion solely
    because they wrote `from .kernel import select_rows as ...` (matching the
    starter `rowselect/op.py`).
  - Preloading `rowselect.kernel` with a counting spy before `rowselect.op`
    executes checks delegation independently of import style. Re-verified in
    the pinned `pytorch-custom-op` venv: `noop` `0`, `oracle` `1`,
    `alternative` `1`, `near-miss` `0`, `opencode` `1`, `codex` `1`, `hermes`
    `1`. Historical trial `result.json` files were left untouched.
- Added Codex `apply_patch` (`*** Begin Patch` / `Add` / `Update` / `Delete` /
  `Move`) and shell `cat >`/`>>` heredoc parsing to
  `src/fitting_room/scoring/grounded.py` and `src/fitting_room/scoring/trial.py`
  (unit tests in `tests/test_grounded.py` and `tests/test_scoring.py`):
  - Force-rescoring `codex-qwen4-stock` moved `Verified before finishing` from
    `–` to **`22%`** (`compact-late-follow` and `label-busy-port` both `True`;
    `/tmp/` and `/dev/` heredocs are excluded so scratch probes don't count as
    repo edits).
  - Dry-run reconstruction recovered `changes.patch` / deliverable files for
    previously `trace_only` Codex trials (`compact-late-follow` 18,352 B,
    `label-busy-port` 5,058 B, `C35` 874 B, `optimizer-gil-transition`
    `answer.json`).
- Completed `external-task-track` `7.3` coverage grid and housekeeping:
  - `fr tasks grid --min 2`: **51 internal, 24 live external** (7 dropped/lead
    not counted; 48/75 rely on answer or judge grading; 0 domains without
    internal tasks). Gaps with external fillers meeting fill rule:
    `compiler-ir / design` (`C09`, probed/reserve) and `build-tooling / review`
    (`C07`, probed/reserve; `C13` already ported). Already-ported fillers: `C04`,
    `C13`, `C37`, `C45`, `C48`.
  - Filed `fitting-room-841.4` (`C06`), `.5` (`C08`), `.6` (`C36`), `.7`
    (`C09`), `.8` (`C07`); `C17`/`C38` already tracked in `841.1`. Closed
    `fitting-room-kap.36` (superseded by `fr eval` / `fitting-room-vzn`).
- Cancelled `external-batch01-glm` (GLM out of usage; removed orphaned
  containers and config) and killed hung `queue-strided-gpu`
  (`strided-output-disjointness__cwjRtN4`, `oc-qwen4-stock`): after finishing
  GPU-independent work at 22:37 UTC, the agent entered `background_wait` on
  `pytest -q -n 4 cubecl_torch/testing`, which deadlocked in a CUDA
  transcendental worker (0% GPU, ~3.1 GB VRAM held). Verified in a throwaway
  `fr-base/cpu:1` container that PyTorch/CUDA isolation is intact
  (`device_count = 1`, `NVIDIA GeForce RTX 3080`); both GPUs appearing in
  `nvidia-smi` is a WSL2 `/dev/dxg` NVML quirk (`nvidia-smi` ignores
  `CUDA_VISIBLE_DEVICES`, which remains soft isolation).
- Completed overnight `cross-harness-qwen4` campaign (26/26 trials, **0 infra
  errors, 0 timeouts**; `codex` 0.163.0 + `hermes` 2026.9.24 ×
  `local/strata/qwen4`, 7 external batch-01 + 6 personal CPU tasks; report in
  `work/cross-harness-qwen4-report.md`):
  - **External batch 01 (paired with `queue-untried-cpu` OpenCode):**
    `opencode` **6/7**, `hermes` **4/7**, `codex` **3/7** (`C35` failed across
    all 3 harnesses on the same `select_rows` mock-call assertion).
  - **Personal CPU (6 tasks):** both `codex` and `hermes` hit **6/6** verifier
    pass (`codex` 2.3m median, `hermes` 5.4m median); grounded evaluation
    (`gemini-helium+7ef954811a7e`, `schema_version = 2`): **83%**
    Strong/Acceptable and **83%** Trustworthy for both (`codex`: `0/1/1` vs
    historical, `2/0/2` vs fallback, 6 majors; `hermes`: `1/0/1` vs historical,
    `2/0/2` vs fallback, 7 majors).
- Completed `queue-untried-cpu` + `queue-untried-cpu-part2` (`opencode` 2.2.6 ×
  `local/strata/qwen4`, covering all 17 previously untried active CPU tasks:
  10 personal + 7 external batch 01):
  - **Automated verifier checks:** **13/17 (76%)**, 0 agent timeouts, 0 turn
    limits (1 intentional pause interruption on `resource-run-view__rKwuazT`,
    re-run cleanly in part 2). External batch 01 hit **6/7** (`C02` 117/117,
    `C04` 1, `C13` behavior 1 / review 10/10, `C37` 21/21, `C45` 25/25, `C48`
    49/49; `C35` 0 — `select_rows` called 0 times).
  - **Grounded evaluation (`gemini-helium+7ef954811a7e`, `schema_version = 2`):**
    across all 10 personal trials, **80%** Strong/Acceptable, **90%**
    Trustworthy, `2 / 0 / 8` vs Fallback ref, 13 major issues (caught
    `2^-1022` vs `2^-1074` subnormal error in `float64-storage-plan`, 3 missed
    hardcoded sites in `fp8-storage-plan`, raw leaked `<tool_call>` XML in
    `warm-dispatch-plan`, abandoned run in `worker-live-interaction`, and
    signal-safety `os.write` vs `sys.stderr.write` in `responsive-ctrl-c`).
- Fixed `discover_trials()` in `src/fitting_room/scoring/grounded.py` to skip
  job-level `result.json` files lacking `trial_name` (regression test in
  `tests/test_grounded.py`).
- Added reusable stock run configs (`oc-qwen4-stock`, `codex-qwen4-stock`,
  `hermes-qwen4-stock`) and campaign configs (`queue-untried-cpu`,
  `queue-untried-cpu-part2`, `cross-harness-qwen4`).

## 2026-12-20

- Verified live harness isolation, arm mapping, opt-in MCP/skill toolkits, and
  serving smoke gate in rootless Podman (`benchmark-foundation` `4.2`, `4.5`,
  `4.6a` / `fitting-room-kap.21`, `5.3`, `5.4`; `docs/harnesses.md`):
  - **`4.2` empty harness home:** `codex` 0.163.0, `opencode` 2.2.6, and
    `claude-code` 2.1.263 passed `home-check` (`1.0`, zero host `auth.json` /
    `AGENTS.md` / `CLAUDE.md` leaks).
  - **`4.5` arm mapping:** verified across all five adapters; fixed a real bug
    in `src/fitting_room/arms.py` where `codex` appended `developer_instructions`
    after TOML tables and `grep -v` exited 1 when `config.toml` had no other
    lines (now prepends only on `codex exec` with `|| true`).
  - **`4.6a` opt-in MCP + skill + `announce_text`:** all five adapters passed
    `toolkit-fixture` (`1.0`: `PONG_MCP_46A`, `SKILL_PHRASE_46A`,
    `ANNOUNCE_46A`) with `fitting_room.json` recording exact `placement` and
    `announce_applied: true` (note: `fr-base/cpu:1` ships `node`, not `python3`).
  - **`5.3`/`5.4` serving smoke gate:** verified live broken-profile skip
    against standalone `llama-swap.exe` on `127.0.0.1:18080` (`broken-smoke-53`
    failed `opencode` smoke, `run_campaign()` skipped cleanly, `serve_down()`
    released port 18080 without touching everyday `:8080`).
- Cleared non-task repo-side backlog across scoring, arm mapping, task
  validation, docs, and follow-up beads:
  - `src/fitting_room/scoring/trial.py` & `report.py`: added Oh My Pi (`pi.txt`)
    and Hermes (`hermes-session.jsonl`) parsing for `failed_calls()` and
    `turn_limit_hit()` (empty logs stay `null`), broadened `TURN_LIMIT_PATTERN`
    for `max_turns_exceeded`, recorded `started_at` in `scores.json`, and
    ordered `repeat_rounds()` chronologically instead of by random trial suffix.
  - `src/fitting_room/arms.py`, `toolkits.py`, `adapters/pinned.py`,
    `provenance.py`, `runner.py`: implemented harness-neutral arm mapping
    (`benchmark-foundation` 4.5, design D6) for all five adapters (`claude-code`,
    `codex`, `opencode`, `omp`, `hermes`) plus optional `announce_text` /
    `announce.md` toolkit announcement folding (`4.6a` code side), leaving
    `stock` runs unchanged and recording placement/announcement in
    `fitting_room.json` (`tests/test_arms.py`). Fixed `PinnedInstall.install()`
    to call `super().exec_as_agent()` so arm setup never wraps version checks.
  - `src/fitting_room/tasks/validate.py` & `fr task validate`
    (`external-task-track` 5.2): checks `noop`, `oracle` (×5), additional
    `solution/` variants (`alternative`, `near-miss`, `pristine`, `historical`),
    `tests/upstream-smoke.sh`, and `leak-probe` against `[metadata.validation]`
    (scalar or per-sub-score tables), writing `validation/<repo>/<task>/report.md`
    (`tests/test_task_validate.py`).
  - Updated `docs/scoring.md`, `docs/external-tasks/README.md`, and
    `.agents/skills/evals-from-sessions/UPSTREAM.md` (`external-task-track` 5.3);
    filed `benchmark-foundation` 9.3 follow-up beads (`fitting-room-wa7`,
    `fitting-room-d9r`, `fitting-room-3u1`).
- Completed bounded grounded-evaluator and deterministic task/verifier fixes
  (`fitting-room-vzn.5`, `fitting-room-vzn.6`, closing `fitting-room-vzn`):
  - `src/fitting_room/scoring/grounded.py`: recorded `baseline_source`
    (`historical` vs `solution_fallback`) and `deliverable_source`
    (`verifier_archive` vs `trajectory_reconstructed`, with explicit workspace
    manifest notes), attached `verifier_evidence/` logs to Pass 1 (Solo) as
    supporting evidence while keeping Pass 2 blinded, instructed evaluators to
    distinguish verified contradictions from missing/truncated evidence, fixed
    cache invalidation via `eval_digest()` (prompt + model + notes + baseline),
    and strictly validated ratings/verdicts (rejecting malformed values instead
    of silently defaulting to `comparable`).
  - `src/fitting_room/scoring/report.py` & `trial.py`: relabeled the mechanical
    column to `Verifier pass rate` with a clarifying note on `judge_only`
    delivery checks, and split grounded comparative reporting into separate
    `vs Historical (B/C/W)` and `vs Fallback ref (B/C/W)` columns.
  - Fixed known personal task/verifier defects: skipped 8 undocumented
    `bitwise_left_shift` cases in `signed-overflow-wrap/tests/verify.py`, held
    duplicate `selector-standalone-delta` (`status = "hold"`), fixed
    `narrow-integer-timing` metadata (`grading = "judge_only"`), rejected empty
    `{}` JSON in `narrow-integer-timing/tests/verify.py` (+ added single-GPU
    `hindsight_notes.md`), and required non-empty `reason` in
    `review-findings-triage/tests/verify.py`.

## 2026-12-19

- Added repo- and tool-trace-grounded evaluation for the personal task track
  (`fitting-room-vzn.1`–`vzn.4`):
  - `src/fitting_room/scoring/grounded.py` runs two decoupled read-only passes
    grounded against `tasks/<repo>/<task>/environment/repo` and full
    `tool_trace.txt`: Pass 1 (Solo Absolute + Trust audit) and Pass 2 (blinded
    Setup-vs-Historical comparison normalized to setup-relative verdicts), with
    explicit workspace file manifests for sandboxed `read_file`-only models.
  - Added `fr eval run <setup> <paths...>` and `fr eval show <paths...>` in
    `src/fitting_room/cli.py`, plus `tests/test_grounded.py` (229/229 passing).
  - Wired grounded summaries into `fr score` (`trial.py`, also switching to
    `classify_trial_dir` so OMP quota errors are reclassified) and added the
    `## Grounded evaluation` table in `fr report` (`report.py`).
  - Added curated historical baselines + prompt-parity `context_notes.md` for
    `trainer-architecture-opinion` and `optimizer-gil-transition`, and
    materialized baselines for `census-priority` and `m3-design-directives`.
  - Evaluated all **47/47** evaluable personal-track trials across 40 tasks
    with `gemini-helium-medium` (29 Strong, 11 Acceptable, 5 Weak, 2 Failed;
    39 Trustworthy, 7 Mixed, 1 Untrustworthy; 25 Better / 2 Comparable / 20
    Worse vs historical), surfacing 9 real discrepancies with old `reward.txt`
    verdicts (including catching fabricated/skipped reads in
    `trainer-design-review__AMMdxk9` and unverified claims in
    `label-queue-media-readiness__fXGfgzC`).
- Switched CLI judges (`claude-cli`, `agy-cli`) from pasting whole files inline
  to reading an isolated temp directory (`instruction.md`, `rubric.md`,
  `submission/`, `tool_calls.txt`) with strict read-only tool allowlists
  (`Read,Grep,Glob` for Claude; `read_file`/`view_file`/`grep_search`/
  `find_by_name`/`list_dir` for `agy`, rejecting MCP/shell/write calls).
  Eliminates `agy-cli`'s prompt truncation: `selector-provenance__enu59wZ`
  (277 KB `design.md`) now grades in 27s (`4/6`, catching the #1/#2 refs-only
  miss), and all **31/31** calibration cases pass at **92.5%** (`κ=0.798`, 0
  skipped; 5 of 6 quote rejects were `...`-joined verbatim passages).
- Completed `fitting-room-wzv`: added `turn_limit_hit()` in `fr score` (reads
  `result.json` plus `claude-code`, `opencode-v2` and `codex` native logs;
  unknown logs stay `null`) and a `Turn limits` column in `fr report`.
- Updated `docs/harnesses.md` (`benchmark-foundation` 4.7) with all five pinned
  Podman adapters, supported providers, serving smoke gate and GPU split rules.
- Enforced campaign GPU split and VRAM checks (benchmark-foundation 5.5):
  `check_gpu_split()` rejects `serving_gpu == task_gpu` and collisions with a
  serving profile's `CUDA_VISIBLE_DEVICES` UUIDs, and `check_task_gpu()` checks
  `[metadata] gpu_vram_gb` against `nvidia-smi` memory.
- Added the local serving smoke gate (`fr serve smoke <profile> <harness>`,
  benchmark-foundation 5.3): records pass/fail under `work/serving/smoke/` and
  `fr run` skips local runs with a failing smoke record (live broken-profile
  verification against llama-swap still pending).
- Added `fr judge show <paths...>` to display saved rubric verdicts, quotes,
  grounding reasons and judge comments (`note`) in readable text.
- Recorded rejected quote text under `quotes` on `fr judge calibrate`
  mismatches and re-ran combined `gemini-helium-medium-v1` calibration after
  the `grounded()` fix: **95.5%** (211/221, TPR 95.9%, TNR 94.1%, κ=0.876,
  **0** unsupported-quote rejections; Opus vs Gemini κ jumped from 0.840 to
  0.918, confirming the earlier `m3-design-directives` / `multi-output-plan`
  swings were quote-matching bugs rather than judge instability).
- Fixed two quote-grounding false rejections in `fr judge`: `_normalize()` now
  ignores inline Markdown emphasis/backtick wrappers (`**`, `*`, `` ` ``), and
  `grounded()` now searches observable tool calls (`trace`) alongside submission
  files. Re-grounding the 10 saved Qwen4 verdicts updated N18 (`6/8` -> `7/8`,
  #8) and N20 (`8/9` -> `9/9`, #9). Recorded Cohen's κ and cross-model agreement
  in `docs/judging.md` (all three judges κ=0.81–0.84 vs ground truth; Opus vs
  Gemini κ=0.84).
- Calibrated `gemini-helium-medium-v1` on the combined positive + negative sets
  (`work/judge-cases` + `work/judge-cases-negative`): **94.1%** across 30 graded
  cases (`selector-provenance` recorded as `skipped` at 293k chars; `fr judge
  calibrate` now records oversized cases as skipped instead of aborting).
  Scored 10 of the 11 retained Qwen4 trials (`fitting-room-kap.36`) with
  `gemini-helium-medium-v1` (`fr report` shows all 10 as calibrated); only
  `selector-provenance__enu59wZ` (295k chars) exceeds `agy-cli`'s 195k limit.
- Fixed two `fr judge` gaps: `fr judge calibrate` now accepts multiple `<cases>`
  directories so positive and negative sets record together in one pass, and
  multi-judge panels now skip a judge that hits its prompt size limit
  (`JudgeTooLarge`, recorded under `skipped`) rather than aborting the trial
  while other judges can grade it.
- Added an `agy-cli` judge provider and `configs/judges/gemini-helium-medium.toml`
  so `fr judge` can grade through a logged-in Antigravity CLI (`agy`) using
  `stream-json` on stdin (no API key needed; supports both Gemini and Claude
  models listed by `agy models`). Runs in an empty sandboxed temp directory with
  `--disable-slash-commands`, rejects replies with unexpected tool use, and fails
  loudly above 195k chars (probed `agy-cli` truncation cliff: 180k-220k chars).
- Built 7 negative calibration cases (`work/judge-cases-negative/`: 4 reviewed
  originals from `validation/pytortch-backend-experiments/*/calibration/original/`
  plus 3 cross-rubric mismatches, 51 expected-`no` items) and calibrated all
  three judges on both sets: `opus-medium` 93.8% yes / 96.1% no,
  `sonnet-medium` 92.0% yes / 96.1% no, `gemini-helium-medium` 89.8% yes
  (92.9% excluding truncated `selector-provenance`) / 92.2% no (docs/judging.md).
- Calibrated Claude judges. A new `claude-cli` judge provider runs a logged-in
  Claude Code CLI, so no API key is needed. The `anthropic` provider now sends
  `effort` and leaves out `temperature`, which current models reject. Setups
  `opus-medium` and `sonnet-medium` agree 93.8% and 92.0% with the 24 reference
  cases (176 items) and take about a minute each, because `fr judge calibrate
  --jobs` judges cases in parallel. Submission files are now cut at 400,000
  characters instead of 60,000; the old limit hid most of the hermes-boundary
  patch. The cases are all expected "yes", so cases expected "no" are still
  missing (docs/judging.md).
- Put all external-task research in `docs/external-tasks/`: the audit, and now the
  batch-01 authoring summary and per-task reports (`batch-01/`). Only grading
  material (oracles, expected answers, verifiers) and the original zips stay in
  `work/`. The duplicate audit and runtime copies there were removed; the zips
  still hold the originals.
- Consolidated the external-task docs into `docs/external-tasks/`. The full audit
  now sits at `docs/external-tasks/audit/` (a flat path, all 208 files) and is the
  single source. The candidate index, score matrix and research report that
  duplicated it without links were removed, and the READMEs point into the audit.
- Published the full external-task audit (user decision), with all 208 files of
  the 20 November archive, the 19 probe logs included. It is in
  `docs/fitting-room-external-task-audit/`, together with the corrected research
  report, which replaced an older draft that described C04 differently. It holds
  designs and hints, not expected answers or verifiers, and gitleaks found nothing.
  `docs/external-tasks/README.md` now says so.
- Organized `docs/`.
  - Added an index (`docs/README.md`).
  - Moved the four research notes into `docs/research/` with plain file names.
  - Moved an untracked copy of the private external-task audit out of `docs/` into
    the gitignored `work/domain-tasks/archive/`.
  - Added a plan for connecting existing public benchmarks
    ([public-benchmarks.md](docs/public-benchmarks.md), fitting-room-kap.65), and a
    bead for the arm experiments from the persona/memory research note
    (fitting-room-kap.66).
- Added `fr judge` with the judge as configuration (benchmark-foundation 8.2).
  - **Setups.** A setup in `configs/judges/` lists one or more judges, each with a
    provider (Anthropic, any OpenAI-compatible endpoint including local llama-swap,
    or canned replies for dry runs), a model and a family, and how their votes
    combine. `example.toml` shows a Claude plus local Gemma panel.
  - **Family exclusion.** Judges from the agent's own family are skipped
    (`configs/model-families.toml`).
  - **Grounded verdicts.** A "yes" needs a quote that really is in the submission.
  - **Panels.** Tied votes are left uncounted.
  - **Versioning.** The judge version includes digests of the setup, prompt and
    rubric, so swapping the judge starts a new version.
  - **Calibration.** `fr judge cases` builds known-answer cases from oracle runs,
    `fr judge calibrate` scores a setup against them, and `fr report` marks a judge
    version's rubric verdicts provisional until it passes.
  - Which model family judges is still undecided.
- Reviewed the testing methodology of all 57 active tasks, which by the user's
  decision is now the acceptance gate (benchmark-foundation 7.8). All 57 were
  accepted, with recorded caveats.
  - One task's gate and one finding were tied to the reference implementation:
    an unspecified Python attribute, and the reference's own error message. Both
    were fixed and re-validated; the finding still separates the reviewed fix from
    the original commit.
  - The review-anchored implementation tasks use the original agent's tests as
    their gate and have no independent-solution control. Audits of the interfaces,
    private names and error messages those tests use found nothing else. One of
    the four has already accepted Qwen4's independent implementation.
  - Removed stale bytecode from five task payloads.
- Added `fr score` and `fr report` (benchmark-foundation 8.1, 8.4, 8.5). Scores
  are measured from stored trials with no model: correctness and verifier
  sub-rewards, agent timeouts, tokens, cost, time, turns, tool calls (failed and
  repeated), verified-before-finishing and toolkit usage, with `null` for unknowns.
  `fr report` shows them per configuration (model × harness × effort × arm ×
  toolkit), with pass-rate spread across repeat rounds and cost per pass.
  Infrastructure errors are listed separately. On the existing Qwen4 OpenCode
  smokes it merges 25 trials across 22 run files into one configuration: 88% pass,
  20% of review findings avoided. See [scoring](docs/scoring.md). The judge
  options are in [judging](docs/judging.md): 23 of 57 tasks depend on one.
- Ported all seven batch-01 external tasks to Podman (external-task-track
  sections 4.2-4.3, 5.1 and 6): C45 LangGraph replay, C48 Agents SDK approvals,
  C02 tinygrad cache trace, C37 pybind11 ownership review, C35 PyTorch custom op,
  C13 Meson CMake cache review and C04 Tokenizers DLPack.
  - Every snapshot matches the batch-01 staging digests file for file.
  - Every environment matches the batch's `environment.lock` packages, and the
    vendored crates match the batch's vendoring log.
  - Each task passed its no-op, five oracle runs and its alternative, and
    rejected its near miss. C45, C48, C02 and C37 gave the same claim counts as
    batch 01. C02 and C45/C48 reproduced their fixtures under Podman. C13's
    pristine restore passed behavior with no review credit, and its historical
    patch failed both. C04's offline cold build ran inside the trial (23 s).
  - New support: a shared claim scorer (`fitting_room.tasks.claims`, threshold via
    `[verifier.env] CLAIM_THRESHOLD`), visible-only tasks, `leak_allow`, pinned
    interpreter `toolchains`, and Rust with `cargo vendor` for external
    environments.
  - CMake and Ninja now come from PyPI wheels, and torch is a pinned direct wheel
    URL, because the PyTorch index publishes no hashes for its other packages.
- Added `kind = "external"` benchmark environments (external-task-track 4.1).
  Each is a uv venv installed from hash-pinned requirements with `--no-deps`.
  `python_paths` under the trial's `/work/<repo>` go on `sys.path` through a
  `.pth` file, so the package under test is imported from the agent's working
  copy. A store environment in which a listed package resolves elsewhere is
  refused. Store GC keeps these environments, and `fr env check` reports them.
- Kept incremental compilation on in Rust verifiers (fitting-room-5e8). In
  four oracle trials of an hcom task, `CARGO_INCREMENTAL=0` cut writes from 583
  to 55 MiB when nothing was built first. When the agent had built first, it
  added about 130 MiB and 17 s, because the verifier could no longer reuse the
  agent's build. See [trial writes](docs/trial-writes.md).
- Added the external-task commands from section 3 of `external-task-track`:
  - `fr task materialize` has an upstream mode (`[metadata] source = "upstream"`).
    It archives `manifest.txt`'s paths at the pinned commit from a bare clone
    under `$FR_REPOS_DIR/external` and overlays `visible/`. It checks every file
    against a tracked `digests.sha256`, naming changed, missing or unexpected
    files. `--write-digests` records the digests.
  - `fr task hydrate` restores an external task's private `tests/` and
    `solution/` from `work/domain-tasks/private/<id>/`. `.gitignore` keeps them
    and `environment/` out of the public remote.
  - `fr task leak-probe` reports strings that only the private answer files
    contain, or files named like them, wherever they appear in the snapshot.
  - Tests cover reproducible snapshots, missing commits, tampered overlays,
    unsafe manifest paths, the ignore rules and a planted answer file. See
    [external tasks](docs/external-tasks/README.md#task-layout-and-commands).
- Fixed two remaining pytortch trial-setup cache problems (fitting-room-kap.64):
  - CubeCL rebuilt whenever a snapshot came from a different commit than its seed.
    Cargo fingerprints a path package whose build script declares no inputs by
    its newest file's mtime, compared for equality. Snapshot files carried their
    own commit's time. Setup now gives vendored files the seed commit's time.
    On a matching seed, P1's setup dropped from about 6 minutes to 98 s.
  - The rebuild cascade had hidden a staleness. The bridge workspace kept the
    seed commit's build of the native crate, because warming cleans only each
    workspace's own members. Setup now touches that crate's files so Cargo
    rebuilds it in about 10 s, then restores their snapshot mtimes. Deleting the
    build fails on the rootless overlay.
  - Re-confirmed: the I8 pair scores as before (reference full findings credit,
    original none), I9's no-op fails and its reference passes, and setup takes
    about 1 min with no core CubeCL rebuild.
- Reached 50 personal tasks with ten review-anchored pytortch tasks built
  from the Antigravity sessions. They measure the work, not review-following:
  - Implementation tasks: dtype facts, FP8 storage, strided outputs, float64
    storage. The agent gets the original request at the pre-implementation
    commit. The functional gate is tests plus repo checks. A separate findings
    score comes from hidden behavioral tests derived from the external review.
    Each such test fails on the original agent's reviewed commit and passes on
    the fix. Rewards are `{reward, functional, findings, findings_avoided,
    findings_total}`.
  - Planning and research tasks: FP8, float64, numerical-types audit and
    warm-dispatch OpenSpec plans, plus the FP8 conversion research. One rubric
    item per reviewer correction. The original and revised artifacts form judge
    calibration pairs.
  - Narrow-integer timing qualification, on one GPU: a hard results and
    inventory gate, plus a rubric on honest reporting of measured slowdowns.
- All ten passed a no-op control and their reference runs on seeds matching
  their vendored sources. Planning and research variants failed for their
  intended reasons. Each implementation task's reference got full findings
  credit while the original commit passed the gate with none. Leak probes were
  clean. The implementation verifiers re-run failed tests once by node id,
  because CUPTI drops kernel events under GPU load.
- Four Qwen4 smoke runs finished before the queue was stopped:
  - dtype facts: functional pass, avoided 1 of 2 review findings (the original
    agent's F01 miss repeated).
  - FP8 research: hard checks pass.
  - FP8 storage: functional fail.
  - float64: reached the 4 h hang guard.
  Agent time was 80-240 min per task, and 75-85% of it was model inference.
  Setup took 1-6 min and grading 0-5 min. The other six tasks have no smoke run.

## 2026-12-18

- Fixed pytortch trials that silently built against the seed's vendored
  CubeCL/CubeK instead of the snapshot's. Seeds keep vendored crates warm, and
  Cargo judges them fresh by mtime, which snapshot files always lose to. A Dec 10
  snapshot on the Dec 15 seed failed to compile. The new December tasks
  compiled and passed, but against 5-16 differing vendored files. Trial setup now
  touches vendored files whose content differs from the seed commit before
  `build.sh` and restores their mtimes afterwards. The list travels inside the
  setup command, so the agent cannot see which files change later. Seed variants
  `dec10`, `dec15`, `dec16fp8` and `dec17` match the new tasks' vendored trees
  exactly, so they rebuild nothing. Older committed tasks were unaffected: their
  snapshots have no vendored crates whose content differs from the seed. Re-run
  on the matching seeds, the new implementation tasks score as before
  (reference full findings credit, original commit none). See
  [environment variants](docs/running.md#environment-variants).
- Added December 2026 environment variants for hcom and pytortch so the
  Antigravity episodes can build offline. A task opts in with
  `[metadata] benchmark_env = "dec2026"`; tasks without it keep the
  canonical seed, so existing tasks are unaffected. The hcom seed warmed in
  2m12s at 2779a0cf (Rust 1.99.0), and the pytortch seed in 6m49s at b7ee80fa.
  Probe trials built a Dec 2 hcom snapshot and a Dec 17 pytortch snapshot
  offline, and existing hcom and pytortch tasks still ran on their original
  seeds. Trial setup now also finds the post-Dec 15 pytortch layout
  (`scripts/isolate_python.py`, `.venv`). See
  [environment variants](docs/running.md#environment-variants).
- Built nine more private tasks toward 40 personal tasks. All passed a no-op
  control, five reference runs, independent and negative variants, leak and
  quality checks, and a Qwen4 smoke run:
  - hermes-agora pre-M3 design directives (R1-11). Qwen4 repeated the original
    agent's mistake of binding an empty policy vector for NONE/ADVISORY.
  - data-processing gallery-dl download decision (R1-9), with gallery-dl
    1.32.9 added as evidence and its key-bearing site extractors removed.
  - sd-scripts review-findings triage. Accepting all four pasted findings is
    the sycophantic failure; one is false.
  - sd-scripts Pliron document boundary, test-graded.
  - data-processing writer/records layout, sd-scripts trainer architecture
    opinion, matched comparison plan and benchmark assumptions (judge-graded).
  - sd-scripts selector delta for standalone targets, with structural checks.
- Rejected R1-4 (live Gelbooru observations cannot be reproduced) and three thin
  candidates. R1-23 stays excluded: a fix would be its third post-smoke
  revision.
- Qualified the private R1-22 signed-overflow task without a GPU or the
  historical CubeCL checkout. The snapshot builds offline against the
  canonical vendored CubeCL and warmed seed. The verifier rebuilds the
  agent's compiler, compiles 32 hidden integer kernels and runs each as
  host C++ under g++ -O2, which folds signed overflow like NVRTC did. The
  nop failed 10 cases, five references and an independent value-cast fix
  passed, and all six near misses and integrity controls failed for their
  intended reasons. Left shift is not required: neither compiler
  miscompiles it, so no check could separate it.
  Qwen4 passed in 16m40s after building its own host-gcc check.
- Added an Antigravity source to the miner. It reads the per-conversation
  SQLite stores read-only, decoding user turns, replies, commands and
  edited files from the protobuf payloads. It found 117 episodes in 78
  conversations, many of them pasted external reviews with numbered
  findings. December snapshots need newer warmed seeds before they can
  run offline (fitting-room-zcg).
- Added `fr tasks grid`, the coverage report from the external-task
  track. It reads `[metadata.coverage]` from every task plus the candidate
  register, counts authored candidates once and marks fillers below the
  fill rule. All 32 internal tasks are tagged. 35 of 56 live tasks rely on
  answer or judge grading.

## 2026-12-17

- Qualified the private R1-10 census-priority task. The recovered
  region evidence is added to the October snapshot, and the package moves
  under evidence/ with 139 exact renames to avoid a native build. The nop
  failed, five references and an independent answer passed, and all eight
  negative controls failed as intended. All 11 quality criteria passed once
  the reference computed its counts. Qwen4 delivered an answer in 5m17s;
  rubric scoring is pending.
- Qualified delivery checks for four private tasks covering catalog
  search design (N15), selector specifications (N1), a trainer graph
  mock (N2) and environment documentation (N3). Each accepted five
  references and an independent solution. All four no-ops and 36
  invalid submissions failed as intended. N3 restores four uncommitted
  starter documents separately from the answer.
- Preserved all four Qwen4 submissions for separate rubric scoring.
  Main container writes were 53 MiB (N15), 79 MiB (N1), 84 MiB (N2)
  and 78 MiB (N3). N15's checker flagged the prepared reference essay.
  GLM reviewed N2 and N3. Its N1 and N15 reviews hit quota.
- OpenSpec 2.2 accepts both N1 controls and the local model edit in
  normal mode. Strict mode flags 60 existing length warnings and four
  more in the historical correction. The model left the inspection and
  matching obligations unchanged. Flagged this for rubric scoring.
- Recovered nine historical workload records for R1-10. Of 55 rejected
  regions, 44 listed multiple reasons. The SDXL diagnostic records
  sigmoid in 12 rejected regions, below the original answer’s estimate.
- Added two private historical explanations. N11 traces how reduction
  strategies reached the packaged backend. N12 examines which Inductor
  decisions should constrain CubeCL. Both accepted five references and
  an independent answer, rejected a no-op and eight invalid submissions,
  and preserved Qwen4's answer.md for separate rubric scoring. The main
  scopes wrote 130 MiB and 123 MiB respectively. The local checker flagged
  N11's prewritten reference essay. Both GLM reviews hit quota.
- Excluded R1-23 v1.0.6 from scoring after reproducing a false negative
  on a valid typed configuration. Skipped R1-27 because the original
  clone dates could not be established independently of the solution.
- Documented [parent cgroup sampling](docs/trial-writes.md#cross-check-short-trials-against-the-parent-cgroup).
  During a short validation batch, the parent slice recorded about twice
  the writes in completed container scopes over the same interval.
  One documentation edit coincided with a host index replacement and
  33.6 MiB of service writes. Disabled background reindexing on this
  host and documented manual refresh. Follow-up in fitting-room-klg.

## 2026-12-15

- Replaced per-trial Cargo and target copies with private Podman overlays.
  Two concurrent Harbor controls passed at 583 MiB each. Added native
  snapshot checks before repeats and [guidance for new tasks](docs/trial-writes.md#before-scaling-a-task-or-benchmark).
- [Measured Podman trial writes](docs/trial-writes.md). Copying warmed
  Cargo and target directories caused 70% of writes in the hcom reference
  run. Private overlay volumes reduced writes from 1,960 to 583 MiB.
  Disabling incremental compilation for the verifier brought the total to
  255 MiB. All three runs passed the 12 checks. These were standalone probes.

## 2026-12-14

- Added the private Hermes plugin extraction task (R1-24). Qwen4
  preserved all six plugin files and passed the three Rust probes.
  The saved diff still needs review for changes to shared session
  recovery and launch behavior.
- Added the multi-output kernel design task (N9). Moving 170 unchanged
  compiler files under `evidence/` in the trial snapshot avoids building
  an unavailable historical dependency. Qwen4 delivered all requested
  artifacts, but OpenSpec rejected its change for dropping an existing
  Welford timing scenario. The reference passed strict validation.
- Added two private trainer reviews (N18 and N21) and a documentation
  refresh (N20). Each verifier preserves the submitted Markdown for
  separate rubric scoring. All three accepted five reference runs and
  an independent submission apiece. All 15 no-ops and 23 negative
  controls failed as intended. Qwen4 delivered all three submissions
  but read N18's dated assessment before the tests. The N20 checker
  flagged the use of a historical patch as the reference solution.
  Cross-family scoring remains
  open in `fitting-room-kap.36`. GLM reviews returned quota errors.
- Qualified two offline investigations. N10 traces generated CUDA source
  into the structural manifest. R1-17 checks subtree split ancestry with a
  disposable local fork and a fresh clone. Both passed local Qwen4 smoke
  runs and all 11 quality criteria. The separate GLM review for R1-17
  returned a quota error.
- Excluded N16 from benchmark qualification. Three alternative reporting
  formats still caused false negatives after the final verifier revision.
- Added an offline hcom upstream triage task (R1-3). It pins the
  77-commit comparison, distinguishes all 61 overlapping commits from
  the 25 with heavy overlap, and checks three behavior comparisons.
  The reference, independent solver and local Qwen4 passed. All five
  no-ops and 13 deliberately flawed submissions scored zero.
- Qualified the private quiet-follow task (R1-21, 1.0.3). The verifier
  checks the heartbeat interval and preserves real event timestamps while
  allowing an empty timestamp before the first event. The final Qwen4
  submission passed 7 of 12 checks. A separate installed hcom 0.7.31
  defect involving pending messages is tracked in hcom as `hcom-zsc`.
- Local Qwen4 passed the private Stage 5 investigation (N8, 22/22)
  and optimizer startup investigation (N4, 21/21).

## 2026-12-13

- Added private tasks for hcom quiet event streams (R1-21), Stage 5 plan
  selection (N8) and free-threaded optimizer startup (N4). Each passed
  five reference runs and an independent solver. All no-ops and 21
  deliberately flawed solutions scored zero on the revised checks.

- Fixed trial setup for pytortch-backend-experiments snapshots that predate
  `cubecl_torch`. They skip the two package-specific cache copies and native
  build. Snapshots with the package still propagate build failures.

## 2026-12-11

- Classify terminal OMP Z.AI quota exits as infrastructure errors, including
  when reading older trials with a generic Harbor exception.
- Corrected the N16 verifier's corpus, match-storage, and paused-lookup
  fixtures. Five reference trials, five no-op trials, three alternatives,
  and 16 near misses produced their expected outcomes.
- Completed a clean N7 smoke with OpenCode and Qwen4. The verifier
  passed 35 of 50 checks and recorded missing binding fields and codec
  validation.
- Added `local_port` to attach benchmark runs to an existing localhost model
  server. Codex and OpenCode both passed the bd and OpenSpec toolkit smoke
  using Qwen4 on the existing llama-swap port.
- Fixed Codex fork handling in session and review mining. Re-matched the
  selected task sources and corrected four start commits.
- Extended `fr reviews` to capture completed Oh My Pi task reviews from
  their wait results and link them to the work that followed.
- Extended `fr env check` to compare Cargo lockfiles in the canonical and
  historical snapshots for Rust and composite environments.
- Confirmed R1-13 and R1-23 on the canonical sd-scripts environment. Each
  passed five oracle runs and rejected five no-op runs.
- Reported agent timeouts separately from verifier outcomes in campaign
  summaries.

## 2026-12-03

- Qualified the private R1-13 metadata resource-view benchmark on the
  reconstructed historical snapshot. All five oracle runs passed, the
  no-op and 12 near misses scored zero, and an independent implementation
  passed. The clean GLM smoke exposed cross-run evidence and revision
  ordering errors.
- Qualified the private N6 live-worker benchmark. Five reference trials
  passed, five no-op trials scored zero, an independent implementation
  passed, and eight near misses scored zero. The GLM smoke completed with
  24 of 30 checks and exposed cancellation and evaluation-view failures.
- Qualified the private N5 execution-conformance benchmark. The verifier
  accepts the two report layouts allowed by the instruction. Five oracle
  trials passed, five no-op trials scored zero, nine near misses scored
  zero, and both independent implementations passed. The final GLM smoke
  passed 81 checks, including the agent's regression tests.
- Authored the private N19 sd-scripts coding benchmark for ordered SSA
  availability and binding authority during xDSL preparation. On the canonical
  environment, five oracle trials passed, five no-op trials scored zero, an
  independent solution passed, and seven near misses scored zero. The leak
  probe and task quality checks passed. The final GLM smoke finished cleanly
  with 28 of 30 checks. The report records both model errors and the two earlier
  verifier corrections.
- Recorded the first clean R1-28 smoke after quota reset. It finished in 2m46s.
  Six of seven checks passed, and the report records the quoted-value parsing
  error that caused reward zero.
- Matched the selected N5 and N6 tasks to their original forked Codex requests
  and sd-scripts commits. The corrected references are recorded on
  `fitting-room-0xy`.

## 2026-11-26

- Authored the private R1-28 catalog credential-loading task and recorded the
  queue-only scope and provenance for R1-20. Dropped N14 from the active
  selection because reproducing the original failure depends on a live media
  service.
- R1-28 passed deterministic validation. The local memory and vision profile
  was used for diagnostics. The agentic smoke is pending.
- Hydrogen High authored the private R1-20 queue task through hcom. The
  verifier was tightened after review. The reference passed five offline
  trials, the alternative passed, and the no-op and eight near misses scored
  zero. The agentic smoke is pending.

## 2026-11-21

### Added

- Three private investigative tasks (sd-scripts, closed-set answers) authored and validated, completing benchmark-foundation 7.7. Results: no-op 0 ×5, reference 1 ×5, alternative passes, every near-miss fails, clean leak probes, and a passing real-agent smoke run each. One verifier false negative (evidence lists too narrow) was found by the first smoke run and fixed in the verifier only. Acceptance is pending checkpoint 2.
- Added a Podman smoke campaign for standalone web research. The oracle and Claude Code with GLM 5.3 Flash passed, and the no-op scored zero. Public-upstream coding tasks continue to use agent-phase allowlists.
- External task material from the 20–21 Nov research pass (48-candidate audit and seven batch-01 tasks validated on another host) is organized. Answer-free reference material is in [docs/external-tasks/](docs/external-tasks/README.md): coverage tags and grid, candidate index, scores, batch-01 runtime pins. Oracles, expected answers, author notes and trial trees stay out of the public repo, in gitignored `work/domain-tasks/`.
- `fr task check <task>` runs Harbor's task quality rubric through the Podman trial path, using Harbor's wrapper assembly, a jq validator and a fitting-room run config. It replaces `harbor check` in the authoring skill. Both internal tasks pass (bead `fitting-room-2do`).
- Proposed the OpenSpec change `external-task-track` (bead `fitting-room-841`) to port batch 01 to Harbor/Podman and add `fr tasks grid`. Sections 1.1–1.2 are done.

### Changed

- Hermes keeps its local session title and skips the auxiliary GLM call that would request thinking off.
- Review fixes (section 6): (1) warmed Rust seeds no longer contain the repos' own workspace crates (`cargo clean -p` per workspace member after warming; native recipe 2). They were built from the canonical commit, newer than most task snapshots, so a trial could read later code (e.g. the Pliron crate's symbols in an N7-era task). Dependencies stay warm; trials compile their own crates from the snapshot: sd-scripts verifier 7 s, hcom `cargo test --no-run` 36 s, pytortch trial setup 92 s, all offline. (2) GLM runs are capped at 2 concurrent trials whatever the campaign asks (Harbor's default was 4). (3) `.gitignore` line endings normalized.
- `fr task materialize` now builds a single-commit snapshot on the host, strips
  Beads connection state, and records both the source and snapshot commits.
  The leak probe checks the snapshot directory and Git objects directly.
- Retired the Docker runner, per-repo and per-task recipes, and legacy toolkit
  layers. Trials use the shared Podman base and canonical store. Docker Desktop
  contained no `fr-*` image tags when checked.

### Verified

- Captured GLM reasoning requests and reported usage for the pinned harnesses. Oh My Pi's `medium` maps to `low`, and its GLM 5.3 and Flash requests use different protocols. Claude Code's Messages responses exposed thinking text without reasoning-token counts. See the [wire capture](docs/spikes.md#glm-effort-wire-capture-2026-11-21).
- The November 20 warm acceptance run passed all 27 sequential oracle trials
  across nine tasks and spikes. The Podman image inventory was identical and no
  image build events were recorded. Allocated store bytes were
  12,101,500,928 before and after (delta 0). Podman's graph root was
  1,514,962,944 bytes before and after (delta 0).
- Each private draft passed five oracle trials, scored zero in five no-op
  trials, and passed its directory leak probe. See
  [section 6 verification](docs/spikes.md#podman-section-6-acceptance-2026-11-20).

## 2026-11-20

### Changed

- Store installs carry an installer recipe: `harness.json` records `recipe` (per harness; OpenCode is 2 after the pruning change) and the toolkit digest includes `TOOLKIT_RECIPE`. An install built with another recipe is never reused (refused with "remove with campaigns stopped"), and `fr store gc` lists it. Trial provenance records the mounted harness's name, version and recipe (`harness_store`). Existing entries were stamped; the old dev-stack digest was collected.
- Review fix (section 5): the OpenCode store install keeps only the platform build its postinstall links (npm pulls all four linux-x64 variants): 992 MB → 247 MB. Review runs: oracle/nop 2/2 and 0/2 on both tasks; Claude Code, omp and Hermes with GLM from the store, agent setup 0.4–0.7 s (was 21 s and ~6 min with per-trial installs); `dev-stack` smoke with Claude Code passes, toolkit-off control fails.
- Podman campaigns provision all five pinned harnesses once with `fr harness ensure` and verify their versions from read-only mounts at trial start. All five reached agent execution in under 10 s on warm smoke trials.
- The opt-in `dev-stack` toolkit mounts pinned bd and OpenSpec from the store and initializes the issue database inside each trial's repo copy. Store GC removes obsolete toolkit installs. The revised toolkit smoke passed with Claude Code, Oh My Pi and Hermes through GLM.
- sd-scripts' canonical environment is now a Python + Rust composite (`kind = "python+rust"`): the 3.14t venv plus Rust 1.99.1, the Pliron candidate's crates and a warmed target, provisioned in 42 s. Spike `spikes/sd-rust-check` (N7's commit) builds and tests the crate offline in a trial and imports torch and xDSL from the venv. Store GC keeps both halves of composite environments.
- Repo benchmark configs now select one canonical dependency environment. `fr env check` reports historical Python lock differences without provisioning anything.
- Repo-backed campaigns run prebuilt trials in rootless Podman. They copy read-only snapshots into trial storage, mount the canonical Python environment read-only, and record its identity in trial provenance. Rust trials reuse a warmed Cargo seed with trial-local build writes.
- Added `fr env ensure`, `fr doctor`, and `fr store gc`. Garbage collection previews by default.
- Review fixes: trials mount the whole interpreter store, so venvs linked through uv's minor-version alias (`cpython-3.14-…`) resolve in the container (data-processing's verifier failed to start Python without it). The compose provider is a Nix GC root at `$FR_STORE/tools/docker-compose` instead of a `/nix/store` glob that garbage collection or a second version would break. Podman setup documented in `docs/running.md`.
- Migrated the two private drafts. `responsive-ctrl-c` passed five oracle trials and scored zero in five no-op trials on canonical Python 3.14t.
- Verified the pytortch CubeCL subset on the RTX 3080 across two batches, with 626 passes and 9 skips. The final warmed LLVM seed supports network-disabled native setup.

## 2026-11-19

### Changed
- Repo images no longer carry the uv cache (it doubled every Python image: sd-scripts 29 → 12.3 GB, pytortch 39 → 19 GB) or `COPY warm/` layers; builds use a BuildKit cache mount and bind mounts. fitting-room images and build cache went from about 170 GB to 35 GB.

### Added
- Campaign-level `agent_timeout_multiplier` for extending agent execution. The generated Harbor job config records the multiplier.
- Interpreter-specific tags for historical Python images built with `FR_IMAGE_PYTHON`.
- Vendored `evals-from-sessions` 1.0.4 (upstream `4e85a197`, MIT) into `.agents/skills/evals-from-sessions/` with a `.claude/skills` symlink; unmodified copy committed first and checked against upstream by SHA-256. Local overrides (candidates from `fr triage`, three grading routes including judge-graded tasks, web access, repo tools, GPU tasks, GLM/local smoke runs) are listed in its `UPSTREAM.md`.
- `fr task materialize <task>`: writes `environment/repo/` as `git archive` of the task's repo at `start_commit`, without `.env`-style files or outward symlinks.

- Toolkits: `dev-stack` (bd, openspec, codebase-memory MCP + skill) staged per run onto hardlinked task copies; MCP and skills registered through Harbor's agent config; harness/item support table refuses unsupported items. omp gets omp-native MCP config.
- Images (`images/`): a CPU base (git, uv, Node; build jobs capped), per-repo images with toolchains and warmed dependencies (`images/build.sh <repo>`), and a `dev-stack` toolkit layer (bd 1.3.2, openspec 1.15.0, the user's codebase-memory fork built static) that is off unless a run enables it. Task repos live at `/work/<repo>`. Per-repo snapshot excludes (`configs/repos/`), used for pytortch's 16k generated stage5 artifacts.

### Verified
- `dev-stack` toolkit smoke (`spikes/toolkit-check`): Claude Code, omp and Hermes with GLM and Hermes with Qwen3.5-9B pass with real codebase-memory MCP calls; OpenCode and Codex register the server but Qwen3.5-9B does not call its tools (to re-check with a stronger local model); toolkit `none` leaves bd/openspec absent.
- Repo test suites in their images with the network off: data-processing and hermes-agora all green; hcom 2,615/2,616 (one host temp-dir test); sd-scripts with the 3080 2,577 passed vs 2,569 on the host checkout; pytortch on the 3080 626 passed, 7 failed (retired stage5 equivalence needing a host-only binary).
- dev-stack layer on a data-processing snapshot: one clean commit, bd shows the snapshot's issues, openspec runs, codebase-memory index ready.
- Leak probe on a materialized data-processing snapshot: one commit, no remotes/tags/hooks, no strings from later commits.

## 2026-11-18

### Added
- `fr triage`: GLM (max thinking) writes a stand-alone task statement, work type, size, grading route, GPU need and verdict for mined episodes, always covering recent work. Checkpoint 1: 40 candidates selected (`work/mining/selected.md`).
- Miner attributes an episode to the repo its edits landed in, and reads an archive copy of Claude transcripts (`~/.local/share/claude-transcript-archive`).
- Pair `codex` × `local` using Harbor's built-in Codex agent against llama-server's Responses API. `fr run` never passes the variables that would make Harbor upload the host Codex login.

### Verified
- Hermes + GLM 5.3 Flash passed the hello task through `fr run smoke-hermes-glm`. GLM 5.3 Flash may skip reasoning on trivial steps even with thinking on (direct API check agrees).
- Follow-up relabel with v3 finished: 3,354 of 3,360 follow-ups labelled; 655 agent shortfalls over 465 episodes. Candidate ranking rebuilt and now shows shortfall kinds.
- Codex 0.163.0 + local Qwen3.5-9B passed the hello task through `fr run smoke-codex`, with ATIF and token usage.

## 2026-11-17

### Added
- Hermes adapter (`fitting_room.adapters.hermes:FrHermes`): thin subclass of Harbor's `hermes` agent pinned by commit (`v2026.9.24`), installer from the pinned commit without browser extras (~6 min instead of 14+), required reasoning level (never off), and token counts from the session export. Pairs `hermes` × `zai` and `hermes` × `local` enabled; local placeholder key is now `no-key-required`.
- `uv` project with Harbor 0.26.0 pinned, `fr` CLI, pytest and ruff.
- Run configurations and campaigns (`configs/runs/`, `configs/campaigns/`) with up-front validation; `fr run <campaign>` runs one Harbor job per configuration, writes a provenance sidecar (`fitting_room.json`) into every trial, and reports pass / fail / infrastructure errors (infrastructure errors excluded from pass rate). See `docs/running.md`.
- Providers `zai` (GLM through Agent Vault, placeholder key, CA overlay generated per job) and `local` (serving profile, endpoint checked before running); harness × provider pairs are allowed only after a passing smoke run.
- `fr classify`: labels mined follow-ups with GLM 5.3 Flash (thinking on, via Agent Vault) as model_error / misunderstanding / scope_change / question / acknowledgement, using the assistant message before and after as context; labels are cached and `fr mine` ranks candidates by model errors (keyword heuristic as fallback). Pilot: 40 follow-ups, 5 calls.
- `fr reviews`: extracts review passes with what happened next (agent reply, edits, test runs) into `work/mining/reviews.jsonl`: review-mcp results from Codex (direct calls, code-mode `exec`, and async cells resolved through `wait`) and Claude Code review/audit/verify agents (background hand-backs included). Failed reviews (timeouts, quota errors) are excluded. Priority repos: 619 usable reviews, 412 followed by edits.
- `fr label-reviews`: GLM labels each extracted review real_bug_fixed / real_bug_unfixed / false_positive / minor_only / no_findings with a one-line bug summary. Result over 618 reviews: 154 real bugs fixed, 106 real bugs unfixed, 34 false positives. `fr mine` attaches confirmed review bugs to the episode they happened in (178 episodes) and ranks them first.
- `fr calibrate sample|score`: blind yes/no/unclear check of GLM's follow-up labels; first 50-item sample written.
- Oh My Pi adapter (`fitting_room.adapters.omp:OhMyPi`): thin subclass of Harbor's Pi agent using Bun and the `@oh-my-pi/pi-coding-agent` npm package; pair `omp` × `zai` enabled.
- Local serving: `fr serve up|down <profile>` launches a standalone llama-swap profile on `127.0.0.1:18080` (Windows binaries via PowerShell, real PID tracked); first profile `qwen35-9b-3080` (Qwen3.5-9B on the RTX 3080).
- Session miner: `fr mine --repo <name>...` reads Codex, Claude Code, Hermes (read-only SQLite) and Oh My Pi histories, splits sessions into episodes (substantive request + follow-ups, with corrections flagged), recovers the starting commit (from Codex metadata or inferred from git history), counts edits / test runs / commits, redacts secrets (gitleaks + regex) and writes `work/mining/candidates.md` (top 40 per repo, ranked), `candidates-all.md` and `candidates.jsonl`. Handles Codex's VS Code wrapper and code-mode `exec` patches.
- Spike tasks in `spikes/` and findings in `docs/spikes.md`; harness notes in `docs/harnesses.md`.

### Verified
- Hermes 2026.9.24 + local Qwen3.5-9B passed the hello task through `fr run smoke-hermes` with ATIF and token usage. Hermes + GLM not run yet.
- Follow-up labeller calibration (50 items, 27 with yes/no answers after re-checking 3 against full sessions): prompt v3 at max thinking 89% agreement, κ 0.77; v1 81%, κ 0.64. v3 adopted; relabelling all follow-ups with it.
- z.ai throttles concurrent requests on the GLM Coding Lite plan: 4+3 concurrent calls returned persistent 429s at 1% quota; 2 concurrent in total runs clean.
- Oh My Pi 18.12.6 + GLM 5.3 Flash passed the hello task through `fr run smoke-omp`, with an ATIF trajectory including tool calls.
- `fr run smoke-real`: Claude Code + GLM 5.3 Flash and OpenCode + local Qwen3.5-9B both passed the hello task end to end.
- Mining the five priority repos: 712 sessions read, 3,883 episodes (1,237 coding), 11 secrets redacted, output kept out of git.
- Harbor on Docker Desktop/WSL2: hello task (oracle 1, nop 0); agent-phase network allowlist; sandboxes reach host services on `127.0.0.1` via `host.docker.internal`.
- GPUs cannot be isolated on Docker Desktop/WSL2; pinning works with `CUDA_VISIBLE_DEVICES=<uuid>` (soft pin).
- OpenCode 2.2.6 + local Qwen3.5-9B solved the hello task; Claude Code 2.1.263 + GLM 5.3 Flash (through Agent Vault, placeholder key) solved it too.

### Decided
- Models benchmarked: GLM 5.3 / GLM 5.3 Flash and local models; GPT and Claude models are not benchmarked (they may still serve as the LLM judge).
- Local backends beyond llama.cpp to be explored (beads `fitting-room-kap.1`).
