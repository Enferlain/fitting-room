# Judging: analysis and options

Status (2026-12-19): `fr judge` is built with a swappable judge. Which model family judges is still open; the setup file is the only thing that changes when it is decided.

## What depends on a judge

23 of the 57 active tasks (40%) are graded by a judge only: the planning, design,
research and review tasks. Their hard checks only show that the deliverable exists
and that code was left alone. A few other tasks also carry a rubric next to their
tests. Without a judge, those 23 tasks only tell you whether the agent produced a
document.

Most rubric items are specific yes/no questions anchored in facts or in a reviewer's
correction: whether a plan does a named thing, or whether a stated count stays under
a verified bound. Some need real judgment, such as whether a design opinion is
independent and supported. The first kind is close to checking that content is
present, and current models do that reliably. The second kind is where judges
disagree with people.

## Risks of an LLM judging LLMs

- **Self-preference.** Judges favor output from their own family. The agents here
  are GLM and Qwen models, so the judge must come from a third family.
- **Unsupported passes.** A judge can say "yes" because the answer sounds right, with
  no passage that actually supports it.
- **Noise and prompt sensitivity.** The same item can flip between runs or wording
  changes, and verbosity and position bias skew scores.
- **Drift.** A hosted judge model can change behind the same name.

## Options

1. **One cross-family judge, calibrated on 30 human-labelled trials** (the current
   design, D10). Simple. Every dimension rests on one model's bias, and the labelling
   is a real chore.
2. **Evidence-grounded verdicts.** Every "yes" must quote a passage from the
   submission. `fr judge` checks the quote really is in it (whitespace normalized),
   and an unsupported "yes" counts as "no". This removes the most common judge
   failure cheaply and leaves an audit trail.
3. **A panel of 2-3 judges from different families**, with a majority vote and
   agreement reported per item. Items the judges disagree on are flagged, not scored.
   This costs 2-3 times a single judge, but judging is one call per trial.
4. **Calibration from known answers instead of labels.** Every judged task already
   has a validated reference, which must pass its items, and validation controls. Four
   tasks also have the reviewed original and the corrected artifact; the original
   must fail exactly the corrected items. A judge version is accepted only if it
   scores these known answers correctly. That gives per-item ground truth for free;
   human labels can then be limited to the items judges get wrong or disagree on.
5. **Turn factual items into checked claims.** Where an item is a fact (a count, a
   file, a yes/no decision), the task could ask for a short structured answer
   alongside the document, graded like the external tasks' claims with no model.
   This changes the tasks (version bump) and makes them less natural, so it suits
   fact-heavy tasks only.
6. **No judge.** Report only the hard checks for these 23 tasks and mark the judged
   dimensions unavailable. This is honest but loses the signal on 40% of the
   benchmark.

## Recommendation

Use 2 and 4 as the core, add 3 if a second family is available, and apply 5 only
where a rubric is mostly facts. Judged scores stay separate from measured ones,
versioned (`judge-vN`), and marked provisional until the known-answer calibration
passes. Human labelling then shrinks to spot checks of disagreements, instead of
30 full trials.

## Decisions needed

- **Judge models.** Only z.ai (GLM) and local Qwen models are configured, so the
  judge needs a third family. The benchmark never uses GPT or Claude as agents
  (harnesses.md), so either is cross-family for every trial. That means a hosted Claude, GPT or Gemini (an API key),
  or a local model of another family such as Gemma or Llama, which is cheaper but
  weaker.
- **One judge or a panel.**
- **Whether to add structured answers** to fact-heavy tasks (option 5).
- **How much human labelling** to do beyond disagreements.

## Using `fr judge`

Who judges is configuration, not code. A judge setup is
`configs/judges/<setup>.toml`; see [`example.toml`](../configs/judges/example.toml).
It holds an `id`, an `aggregate` rule (`majority` or `unanimous`) and one or more
`[[judges]]`. Each judge has a name, a `family`, a `provider`, a `model` and
optional `effort`, `temperature`, `base_url` and `api_key_env`. Providers:

- `anthropic`: the Messages API (`api_key_env`, usually `ANTHROPIC_API_KEY`).
  `effort` is sent as `output_config.effort`. Leave `temperature` unset, because
  current Claude models reject sampling parameters.
- `claude-cli`: a logged-in Claude Code CLI (`claude -p`), run with read-only
  tools (`Read,Grep,Glob`) scoped to an isolated temp directory holding only
  `instruction.md`, `rubric.md`, `submission/` and `tool_calls.txt`, with no
  settings and no saved session. It needs no API key. Opus 5.5 needs Claude Code
  2.1.280 or newer; `command` names another executable.
- `agy-cli`: a logged-in Antigravity CLI (`agy`), run via `stream-json` on stdin
  in an isolated sandboxed temp directory holding only `instruction.md`,
  `rubric.md`, `submission/` and `tool_calls.txt`, with `--disable-slash-commands`.
  Only read-only inspection tools (`read_file`, `view_file`, `grep_search`,
  `find_by_name`, `list_dir`) are allowed; any MCP, shell or write tool call
  aborts the verdict. It needs no API key and avoids dumping large files inline
  (so `selector-provenance`'s 277 KB `design.md` runs cleanly without truncation).
  Unlike `claude-cli`, `agy` saves conversation records in its CLI history.
- `openai`: any OpenAI-compatible endpoint, including local llama-swap.
- `static`: canned replies, for tests and dry runs.

To change the judge, edit or add a setup. To build a panel, list several judges.
`opus-medium` and `sonnet-medium` are single Claude judges at medium effort
through `claude-cli`. `gemini-helium-medium` is a single Gemini Helium judge at
medium effort through `agy-cli`.

| Command | What it does |
|---|---|
| `fr judge run <setup> <results...>` | Judges every trial whose task has `tests/rubric.md` and writes `judge/<setup id>.json` in the trial |
| `fr judge show <results...>` | Prints saved verdicts, quotes, grounding reasons and judge comments (`note`) in readable form |
| `fr judge cases <out> <results...>` | Builds known-answer cases from oracle runs: each task's reference must earn "yes" on every item |
| `fr judge calibrate <setup> <cases...>` | Runs the setup on one or more known-answer case directories (e.g. positive + negative sets together), records oversized cases as `skipped`, reports agreement per case and item, and records the result in `work/judge-calibration/` |
| `fr report <results...>` | Adds a rubric section per judge version, marked provisional unless that exact setup passed calibration |

Guards, whichever model judges:

- **Family exclusion.** Judges from the agent's family are skipped. Families are
  matched by patterns in `configs/model-families.toml`. If no judge is left, the
  trial is not judged.
- **Grounded verdicts.** A "yes" counts only with a verbatim quote found in the
  submission or the agent's tool calls (whitespace, case and inline Markdown
  emphasis/backticks normalized). Otherwise it is "no" and the reason is
  recorded.
- **Disagreement.** In a panel, a tied vote marks the item split, and split items
  are not counted.
- **Versioning.** The judge version is `<id>+<setup digest>+<rubric digest>`.
  Editing the setup, the prompt or a rubric starts a new version, and verdicts from
  different versions are never combined.
- **Input.** For CLI judges (`claude-cli`, `agy-cli`), `fr judge` stages an
  isolated temp directory holding only `instruction.md`, `rubric.md`,
  `submission/` (the verifier's saved files) and `tool_calls.txt`, and sends a
  short prompt so the judge reads/searches the files directly instead of pasting
  them inline. HTTP API providers (`anthropic`, `openai`) receive them inline.
  The agent's closing message is always left out.

Calibration on 2026-12-19 used the 24 reference cases from
`results/judge-references/` (176 items, all expected "yes") plus 7 negative cases
in `work/judge-cases-negative/` (51 items, all expected "no": 4 reviewed originals
from `validation/pytortch-backend-experiments/*/calibration/original/` and 3
cross-rubric mismatches):

| Setup | Reference (176 yes) | Negatives (51 no) | Real originals (27 no) | Cross-rubric (24 no) |
|---|---|---|---|---|
| `opus-medium` (Claude Opus 5.5, medium) | 93.8% (165/176) | 96.1% (49/51) | 92.6% (25/27) | 100% (24/24) |
| `sonnet-medium` (Claude Sonnet 5.5, medium) | 92.0% (162/176) | 96.1% (49/51) | 92.6% (25/27) | 100% (24/24) |
| `gemini-helium-medium` (Gemini Helium, medium, `agy-cli`) | 89.8% (158/176)* | 92.2% (47/51) | 85.2% (23/27) | 100% (24/24) |

\*92.9% (158/170) excluding `selector-provenance`, whose 276 KB `design.md` was
silently truncated by `agy-cli` before the size guard was added. Gemini also had
6 unsupported-quote misses (vs 1 for Opus and 0 for Sonnet).

Both Claude judges miss the same reference items, so the misses point at the
cases more than at the judges:

- **roadmap-refresh** items 3, 4, 7 and 8: the reference leaves the old
  `Architecture Overview` body in place beneath the new Kuroiro rework section,
  so the rubric asks more than the reference actually delivers.
- **hermes-boundary** item 1 and **roadmap-refresh** item 9: these ask about state
  or evidence the submission does not hold (the external plugin copy, a
  trajectory). Oracle runs have no trajectory.
- On the reviewed originals, all three judges scored 100% on
  `fp8-conversion-research` and `narrow-integer-timing`, and all three said
  "yes" to `fp8-storage-plan` item 7 (legacy software-codec preservation). On
  `float64-storage-plan`, Opus missed #4, Sonnet missed #1, and Gemini missed #1
  and #4.

Submission files are cut at 400,000 characters each. The limit was 60,000, which
hid two thirds of the 185 KB hermes-boundary patch.

Combined calibration on 2026-12-19 (`work/judge-cases` +
`work/judge-cases-negative`, 31 cases) for `gemini-helium-medium-v1` after
fixing inline Markdown and tool-call normalization in `grounded()` passed at
**95.5%** across 30 graded cases (`selector-provenance` skipped at 293k chars),
with **0** unsupported-quote rejections. The earlier apparent swings on
`m3-design-directives` and `multi-output-plan` were caused by the old quote
matcher rejecting Markdown-stripped quotes, not judge instability.
`fr judge calibrate` now also records rejected quote text under `quotes`.

Across the 221 items graded by all three judges (excluding `selector-provenance`),
every setup clears the OpenSpec 8.3 bar (`≥80%` raw, `κ ≥ 0.6`):

| Setup | Accuracy | TPR (yes) | TNR (no) | Cohen's κ | Unsupported-quote rejects |
|---|---:|---:|---:|---:|---:|
| `gemini-helium-medium-v1` (post-fix) | 95.5% | 95.9% | 94.1% | 0.876 | 0 |
| `opus-medium-v1` | 94.1% | 93.5% | 96.1% | 0.844 | 1 |
| `sonnet-medium-v1` | 92.8% | 91.8% | 96.1% | 0.812 | 0 |

Inter-rater agreement across labs: Opus vs Sonnet **96.9%** (`κ=0.922`), Opus vs
Gemini **96.8%** (`κ=0.918`), Sonnet vs Gemini **96.4%** (`κ=0.908`).

Ten of the 11 retained Qwen4 trials (`fitting-room-kap.36`) are scored with
`gemini-helium-medium-v1` and show `(calibrated)` in `fr report`; only
`selector-provenance__enu59wZ` (295k chars) exceeds `agy-cli`'s 195k limit.
After fixing `grounded()` to ignore inline Markdown wrappers and search tool
calls, `N18` moved from `6/8` to `7/8` and `N20` moved from `8/9` to `9/9`.

Workspace-mode calibration on 2026-12-19 for `gemini-helium-medium-v1`
(digest `41f65c2ae2e2`, all **31/31** cases, **0 skipped**, including
`selector-provenance` at **100%**): **92.5%** (`210/227`, TPR **92.6%**, TNR
**92.2%**, `κ = 0.798`). Five of the six unsupported-quote rejections were real
verbatim passages joined with `...` ellipses (revealed by the new `quotes`
field). `selector-provenance__enu59wZ` (`kap.36`) scored **4/6** in 27s, catching
the exact refs-only miss (#1, #2). Note: the other 10 Qwen4 trials still hold
verdicts from the earlier inline digest (`4f578fff36b7`) until re-scored.

`configs/judges/dry-run.toml` runs the whole path offline with canned replies.
Known-answer cases also hold verdicts for originals (expected "no" on the corrected
items). Those cases are written by hand from calibration pairs, and they stay in
`work/` because they contain private material.
