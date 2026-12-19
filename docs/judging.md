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
`[[judges]]`. Each judge has a name, a `family`, a `provider` (`anthropic`, `openai`
for any OpenAI-compatible endpoint including local llama-swap, or `static` for
canned replies), a `base_url`, a `model` and an optional `api_key_env`. To change
the judge, edit or add a setup. To build a panel, list several judges.

| Command | What it does |
|---|---|
| `fr judge run <setup> <results...>` | Judges every trial whose task has `tests/rubric.md` and writes `judge/<setup id>.json` in the trial |
| `fr judge cases <out> <results...>` | Builds known-answer cases from oracle runs: each task's reference must earn "yes" on every item |
| `fr judge calibrate <setup> <cases>` | Runs the setup on the cases, reports agreement per case and item, and records the result in `work/judge-calibration/` |
| `fr report <results...>` | Adds a rubric section per judge version, marked provisional unless that exact setup passed calibration |

Guards, whichever model judges:

- **Family exclusion.** Judges from the agent's family are skipped. Families are
  matched by patterns in `configs/model-families.toml`. If no judge is left, the
  trial is not judged.
- **Grounded verdicts.** A "yes" counts only with a verbatim quote found in the
  submission (whitespace and case normalized). Otherwise it is "no" and the reason
  is recorded.
- **Disagreement.** In a panel, a tied vote marks the item split, and split items
  are not counted.
- **Versioning.** The judge version is `<id>+<setup digest>+<rubric digest>`.
  Editing the setup, the prompt or a rubric starts a new version, and verdicts from
  different versions are never combined.
- **Input.** The submission is the verifier's saved files: the deliverable under
  `verifier/artifacts/` or beside it. The judge also sees the instruction, the
  rubric and the agent's tool calls. The agent's closing message is left out.

`configs/judges/dry-run.toml` runs the whole path offline with canned replies.
Known-answer cases also hold verdicts for originals (expected "no" on the corrected
items). Those cases are written by hand from calibration pairs, and they stay in
`work/` because they contain private material.
