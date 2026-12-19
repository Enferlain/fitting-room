"""Claim-ledger verifier for external tasks (external-task-track design D4).

Standard library only: task porting copies this file into a task's private
``tests/`` and ``test.sh`` runs it in the trial. It holds no answers; the expected
ledger is the task's private ``tests/expected.json``.

Each leaf of the expected JSON is one claim, compared strictly (JSON-equal) with
the same path in the answer. Lists of objects also claim their length. No answer
code is executed. The reward is 1 only when ``passed >= threshold``; the default
threshold is every claim, matching the batch-01 audit (42/49 is a rejection). A task
sets another threshold with ``[verifier.env] CLAIM_THRESHOLD`` in ``task.toml``.

usage: python claims.py EXPECTED ANSWER LOGDIR [--threshold N]
"""

from __future__ import annotations

import json
import os
import stat
import sys
from pathlib import Path

MAX_BYTES = 1_048_576
_MISSING = object()


def read_answer(path: str):
    """The parsed answer, or None when it is missing, not a regular file, too big or not JSON."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return None
    with os.fdopen(fd, "rb") as handle:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
            return None
        try:
            return json.loads(handle.read(MAX_BYTES + 1))
        except (ValueError, UnicodeDecodeError):
            return None


def claims(expected, submitted, path: str = ""):
    if isinstance(expected, dict):
        submitted = submitted if isinstance(submitted, dict) else {}
        for key, value in expected.items():
            yield from claims(value, submitted.get(key, _MISSING), f"{path}/{key}")
    elif isinstance(expected, list) and any(isinstance(item, dict) for item in expected):
        submitted = submitted if isinstance(submitted, list) else []
        yield path + "/length", len(expected) == len(submitted)
        for index, value in enumerate(expected):
            actual = submitted[index] if index < len(submitted) else _MISSING
            yield from claims(value, actual, f"{path}/{index}")
    else:
        yield (
            path,
            submitted is not _MISSING
            and (json.dumps(expected, sort_keys=True) == json.dumps(submitted, sort_keys=True)),
        )


def score(expected, answer, threshold: int | None = None) -> dict:
    results = dict(claims(expected, answer))
    total = len(results)
    threshold = total if threshold is None else threshold
    passed = sum(results.values())
    return {
        "passed": passed,
        "total": total,
        "threshold": threshold,
        "answer": "missing or malformed" if answer is None else "parsed",
        "failed": [name for name, ok in results.items() if not ok],
        "reward": int(answer is not None and passed >= threshold),
    }


def main(argv: list[str]) -> int:
    args = list(argv)
    env = os.environ.get("CLAIM_THRESHOLD")
    threshold = int(env) if env else None
    if "--threshold" in args:
        at = args.index("--threshold")
        threshold = int(args[at + 1])
        del args[at : at + 2]
    expected_path, answer_path, logs = args
    result = score(json.loads(Path(expected_path).read_text()), read_answer(answer_path), threshold)
    logs_dir = Path(logs)
    logs_dir.mkdir(parents=True, exist_ok=True)
    (logs_dir / "claims.json").write_text(json.dumps(result, indent=1) + "\n")
    reward = {
        "reward": result["reward"],
        "claims_passed": result["passed"],
        "claims_total": result["total"],
    }
    (logs_dir / "reward.json").write_text(json.dumps(reward) + "\n")
    (logs_dir / "reward.txt").write_text(f"{result['reward']}\n")
    print(json.dumps(reward))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
