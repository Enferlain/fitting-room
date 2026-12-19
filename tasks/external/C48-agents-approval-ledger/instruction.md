<!-- external task C48; the statement is visible/TASK.md in the trial -->
# Audit a two-call review in the label workflow

An agent requests two harmless local function calls. The reviewer approves the preview for this call and denies archiving. The service serializes and reloads the run before continuing. Later it starts an independent run with the same plain context. We need to know what the reviewer decided, what the runner actually dispatched, and what the model received.

Run `python fixture.py` in the supplied Agents SDK snapshot. Submit `answer.json` with the stage ledger using the fixture's JSON fields and the `interpretation` object defined in `answer-format.json`. Keep app context and approval-bearing SDK state distinct. The model and tools are local and deterministic.

The repository is in your working directory. Write `answer.json` there.
