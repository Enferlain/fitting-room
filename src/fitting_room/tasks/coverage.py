"""Coverage tags and the pattern x domain grid (external-task-track design D6).

A port of ``docs/external-tasks/grid.py``. Entries come from two places:

1. every ``tasks/**/task.toml`` with a ``[metadata.coverage]`` table;
2. the tracked candidate register ``docs/external-tasks/candidates.toml``
   (``[[task]]`` entries, tags and titles only).

A register entry whose id matches an authored task is counted once, from the task,
and reported as authored. Tasks without a coverage table are counted as untagged;
tasks with an incomplete table are skipped with their missing fields. The field
vocabularies are documented in ``docs/external-tasks/task-coverage.md``.
"""

from __future__ import annotations

import tomllib
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

PATTERNS = ["bugfix", "feature", "refactor", "perf", "investigation", "review", "design", "docs"]
DOMAINS = [
    "ml-compiler",
    "ml-runtime",
    "ml-training",
    "compiler-ir",
    "native-interop",
    "concurrency",
    "build-tooling",
    "agent-infra",
    "data-storage",
    "dev-env",
    "numerics",
    "web-app",
]
EVIDENCE_RANK = {"validated": 0, "probed": 1, "adjacent": 2, "source": 3}
STATUS_RANK = {
    "active": 0,
    "pilot": 0,
    "pilot-pending": 1,
    "hold": 2,
    "reserve": 2,
    "calibration": 3,
    "deferred": 4,
    "lead": 5,
    "dropped": 6,
}
INACTIVE = {"dropped", "lead"}
REQUIRED = [
    "id",
    "track",
    "repo",
    "title",
    "pattern",
    "domains",
    "languages",
    "env",
    "setup",
    "grading",
    "evidence",
    "status",
]
ENUMS = {
    "track": {"internal", "external"},
    "pattern": set(PATTERNS),
    "env": {"cpu", "gpu-optional", "gpu-required"},
    "grading": {"existing_tests", "new_test", "checkable_answer", "judge_only"},
    "evidence": set(EVIDENCE_RANK),
    "status": set(STATUS_RANK),
}
#: An external candidate is proposed for authoring only with at least this evidence.
FILL_RULE_EVIDENCE = "probed"


@dataclass
class Coverage:
    entries: list[dict] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    skipped: list[tuple[str, list[str]]] = field(default_factory=list)  # (id or path, missing)
    untagged: list[str] = field(default_factory=list)  # task directories
    authored: list[tuple[str, str]] = field(default_factory=list)  # (register id, task dir)


def check_entry(entry: dict, where: str) -> tuple[list[str], list[str]]:
    """Missing required fields, and warnings for values outside the vocabularies."""
    missing = [k for k in REQUIRED if k not in entry]
    warnings = []
    if missing:
        return missing, warnings
    tid = entry["id"]
    for key, allowed in ENUMS.items():
        if entry[key] not in allowed:
            warnings.append(f"{tid} {key}={entry[key]!r} not in {sorted(allowed)}")
    for d in entry["domains"]:
        if d not in DOMAINS:
            warnings.append(f"{tid} unknown domain {d!r} (counted anyway)")
    return missing, warnings


def _task_files(tasks_dir: Path) -> list[Path]:
    """task.toml files of tasks, excluding anything inside a snapshot or control copy."""
    out = []
    for path in sorted(tasks_dir.rglob("task.toml")):
        parts = path.relative_to(tasks_dir).parts
        if "environment" in parts[:-1]:
            continue
        out.append(path)
    return out


def collect(tasks_dir: Path | None, register: Path | None) -> Coverage:
    cov = Coverage()
    seen: dict[str, str] = {}

    def add(entry: dict, where: str) -> None:
        missing, warnings = check_entry(entry, where)
        if missing:
            cov.skipped.append((entry.get("id", where), missing))
            return
        cov.warnings += warnings
        if entry["id"] in seen:
            cov.warnings.append(f"duplicate id {entry['id']} ({seen[entry['id']]}, {where})")
        seen[entry["id"]] = where
        cov.entries.append(entry)

    authored: dict[str, str] = {}
    if tasks_dir is not None and tasks_dir.is_dir():
        for path in _task_files(tasks_dir):
            meta = tomllib.loads(path.read_text()).get("metadata", {})
            tags = meta.get("coverage")
            task = str(path.parent)
            if tags is None:
                cov.untagged.append(task)
                continue
            if "id" in tags:
                authored[tags["id"]] = task
            add(dict(tags), task)
    if register is not None and register.is_file():
        for entry in tomllib.loads(register.read_text()).get("task", []):
            tid = entry.get("id")
            if tid in authored:
                cov.authored.append((tid, authored[tid]))
                continue
            add(entry, str(register))
    return cov


def _table(header: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def below_fill_rule(entry: dict) -> bool:
    return EVIDENCE_RANK[entry["evidence"]] > EVIDENCE_RANK[FILL_RULE_EVIDENCE]


def report(cov: Coverage, min_internal: int = 1) -> str:
    """The grid report as Markdown, in grid.py's layout plus fill-rule markers."""
    lines: list[str] = []
    say = lines.append
    tasks = cov.entries
    live = [t for t in tasks if t["status"] not in INACTIVE]
    internal = [t for t in live if t["track"] == "internal"]
    external = [t for t in live if t["track"] == "external"]

    domains = DOMAINS + sorted({d for t in live for d in t["domains"]} - set(DOMAINS))
    cell: dict = defaultdict(lambda: {"internal": [], "external": []})
    for t in live:
        for d in t["domains"]:
            cell[(d, t["pattern"])][t["track"]].append(t)

    say(
        f"# Coverage: {len(internal)} internal, {len(external)} live external "
        f"({len(tasks) - len(live)} dropped/lead not counted)\n"
    )
    if cov.untagged or cov.skipped or cov.authored:
        if cov.untagged:
            say(f"_{len(cov.untagged)} tasks have no [metadata.coverage] and are not counted._")
        for tid, missing in cov.skipped:
            say(f"_Skipped {tid}: missing {', '.join(missing)}._")
        for tid, task in cov.authored:
            say(f"_{tid} is authored as {task}; counted once, from the task._")
        say("")

    say("## Pattern × domain (I = internal, E = external)\n")
    rows = []
    for d in domains:
        r = [d]
        for p in PATTERNS:
            c = cell[(d, p)]
            ni, ne = len(c["internal"]), len(c["external"])
            r.append("" if ni == ne == 0 else f"I:{ni} E:{ne}")
        rows.append(r)
    say(_table(["domain"] + PATTERNS, rows))

    say(f"\n## Gaps (internal < {min_internal}) with external fillers\n")
    any_gap = False
    for d in domains:
        for p in PATTERNS:
            c = cell[(d, p)]
            if len(c["internal"]) >= min_internal or not c["external"]:
                continue
            any_gap = True
            fillers = sorted(
                c["external"],
                key=lambda t: (EVIDENCE_RANK[t["evidence"]], STATUS_RANK[t["status"]]),
            )
            desc = ", ".join(
                f"{t['id']} ({t['evidence']}, {t['status']}"
                + ("; below fill rule" if below_fill_rule(t) else "")
                + ")"
                for t in fillers
            )
            say(f"- **{d} / {p}** (internal {len(c['internal'])}): {desc}")
    if not any_gap:
        say("_No gaps that external candidates could fill._")

    empty_internal = [d for d in domains if not any(cell[(d, p)]["internal"] for p in PATTERNS)]
    say("\n## Domains with no internal tasks\n")
    say(", ".join(empty_internal) or "_none_")

    def marginal(name: str, key: str, multi: bool = False) -> None:
        ci, ce = Counter(), Counter()
        for t in internal:
            ci.update(t.get(key, []) if multi else [t.get(key, "—")])
        for t in external:
            ce.update(t.get(key, []) if multi else [t.get(key, "—")])
        # Count, then name: grid.py left ties in set order, which varies between runs.
        keys = sorted(set(ci) | set(ce), key=lambda k: (-(ci[k] + ce[k]), str(k)))
        say(f"\n## By {name}\n")
        say(_table([name, "internal", "external"], [[k, ci[k], ce[k]] for k in keys]))

    marginal("pattern", "pattern")
    marginal("language", "languages", multi=True)
    marginal("env", "env")
    marginal("grading", "grading")
    marginal("evidence", "evidence")
    marginal("demands", "demands", multi=True)
    marginal("familiarity", "familiarity")

    judged = [t for t in live if t["grading"] in ("checkable_answer", "judge_only")]
    if live:
        say(f"\n_{len(judged)}/{len(live)} live tasks rely on answer or judge grading._")
    return "\n".join(lines) + "\n"
