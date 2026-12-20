"""`fr report`: per-configuration, per-dimension tables (spec: trial-scoring).

Dimensions stay separate; nothing is collapsed into one score. Infrastructure errors
are excluded from pass rates and listed on their own. A configuration is a run
(model x harness x arm x toolkit); results are grouped by task version and judge
version so scores from different versions never mix.
"""

from __future__ import annotations

import statistics
from collections import defaultdict


def _median(values):
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else None


def _rate(values):
    values = [v for v in values if v is not None]
    return sum(1 for v in values if v) / len(values) if values else None


def _fmt(value, kind="num"):
    if value is None:
        return "–"
    if kind == "pct":
        return f"{100 * value:.0f}%"
    if kind == "usd":
        return f"${value:.4f}" if value < 1 else f"${value:.2f}"
    if kind == "sec":
        return f"{value / 60:.1f}m" if value >= 120 else f"{value:.0f}s"
    if isinstance(value, float):
        if value.is_integer():
            return f"{int(value):,}"
        return f"{value:.2f}" if value < 100 else f"{value:,.0f}"
    return f"{value:,}" if isinstance(value, int) else str(value)


def repeat_rounds(scores: list[dict]) -> list[float]:
    """Pass rate per repeat round: the k-th trial of each task forms round k."""
    by_task = defaultdict(list)
    for s in scores:
        if s["correctness"]["status"] == "infra_error":
            continue  # not scored
        by_task[(s["task"]["name"], s["task"]["version"])].append(s)
    rounds = defaultdict(list)
    for trials in by_task.values():
        for k, s in enumerate(
            sorted(trials, key=lambda s: (s.get("started_at") or "", s["trial"]))
        ):
            rounds[k].append(s["correctness"]["status"] == "pass")
    return [sum(r) / len(r) for _, r in sorted(rounds.items())]


def _runs(trials: list[dict]) -> str:
    names = sorted({t["run"] for t in trials})
    return names[0] if len(names) == 1 else f"{names[0]} (+{len(names) - 1})"


def summarize(scores: list[dict]) -> dict:
    valid = [s for s in scores if s["correctness"]["status"] != "infra_error"]
    passed = [s for s in valid if s["correctness"]["status"] == "pass"]
    rounds = repeat_rounds(valid)
    costs = [s["cost_usd"] for s in valid]
    known_cost = [c for c in costs if c is not None]
    findings = [
        (
            s["correctness"]["checks"].get("findings_avoided"),
            s["correctness"]["checks"].get("findings_total"),
        )
        for s in valid
        if "findings_total" in s["correctness"]["checks"]
    ]
    tool = [s["tool_calls"] or {} for s in valid]
    return {
        "trials": len(scores),
        "infra_errors": len(scores) - len(valid),
        "tasks": len({s["task"]["name"] for s in valid}),
        "pass_rate": len(passed) / len(valid) if valid else None,
        "pass_rate_rounds": rounds,
        "findings_rate": sum(a for a, _ in findings) / sum(t for _, t in findings)
        if findings
        else None,
        "agent_timeouts": sum(1 for s in valid if s["limits"]["agent_timeout"]),
        "turn_limits": sum(1 for s in valid if s["limits"].get("turn_limit")),
        "cost_total": sum(known_cost) if len(known_cost) == len(costs) and costs else None,
        "cost_per_pass": (sum(known_cost) / len(passed))
        if passed and len(known_cost) == len(costs)
        else None,
        "tokens_in": _median([(s["tokens"] or {}).get("input") for s in valid]),
        "tokens_out": _median([(s["tokens"] or {}).get("output") for s in valid]),
        "agent_time": _median([s["time_sec"]["agent"] for s in valid]),
        "turns": _median([s["turns"] for s in valid]),
        "tool_calls": _median([t.get("total") for t in tool]),
        "failed_calls": _median([t.get("failed") for t in tool]),
        "repeated_calls": _median([t.get("repeated_identical") for t in tool]),
        "verified": _rate([s["verified_before_finishing"] for s in valid]),
    }


def configuration(score: dict) -> str:
    """A configuration's label: model / harness@version / effort / arm / toolkit."""
    c = score.get("config") or {}
    if not any(c.values()):
        return score["run"]
    harness = c.get("harness") or score.get("harness") or "?"
    if c.get("harness_version"):
        harness += f"@{str(c['harness_version'])[:12]}"
    parts = [
        c.get("model") or score.get("model") or "?",
        harness,
        c.get("effort"),
        c.get("arm"),
        c.get("toolkit"),
    ]
    return " / ".join(str(p) for p in parts if p)


def render(scores: list[dict], calibrated: dict[str, bool] | None = None) -> str:
    """``calibrated`` maps a judge setup (``id+digest``) to whether it passed calibration."""
    calibrated = calibrated or {}
    groups = defaultdict(list)
    for s in scores:
        groups[configuration(s)].append(s)
    versions = sorted({(s["task"]["version"] or "?") for s in scores})
    lines = [
        "# Benchmark report",
        "",
        f"Task versions: {', '.join(versions)}.",
        "",
        "## Automated verifier checks",
        "",
        "*(Mechanical verifier pass rate only — includes delivery-only checks on `judge_only` "
        "tasks; see Grounded evaluation below for substantive quality and trustworthiness.)*",
        "",
        "| Configuration | Runs | Tasks | Trials | Verifier pass rate | Spread (rounds) | "
        "Findings | Agent timeouts | Turn limits | Infra errors |",
        "|---|---|---:|---:|---:|---|---:|---:|---:|---:|",
    ]
    summaries = {run: summarize(trials) for run, trials in sorted(groups.items())}
    for run, trials in sorted(groups.items()):
        s = summaries[run]
        rounds = s["pass_rate_rounds"]
        spread = (
            f"{_fmt(min(rounds), 'pct')}–{_fmt(max(rounds), 'pct')} ({len(rounds)})"
            if len(rounds) > 1
            else "–"
        )
        lines.append(
            f"| {run} | {_runs(trials)} | {s['tasks']} | {s['trials']}"
            f" | {_fmt(s['pass_rate'], 'pct')} | {spread} | {_fmt(s['findings_rate'], 'pct')}"
            f" | {s['agent_timeouts']} | {s['turn_limits']} | {s['infra_errors']} |"
        )
    lines += [
        "",
        "## Cost and effort (medians per trial, infrastructure errors excluded)",
        "",
        "| Configuration | Cost total | Cost per pass | Input tokens | Output tokens | "
        "Agent time | Turns | Tool calls | Failed calls | Repeated calls | "
        "Verified before finishing |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for run, s in summaries.items():
        lines.append(
            f"| {run} | {_fmt(s['cost_total'], 'usd')} | {_fmt(s['cost_per_pass'], 'usd')}"
            f" | {_fmt(s['tokens_in'])} | {_fmt(s['tokens_out'])} | {_fmt(s['agent_time'], 'sec')}"
            f" | {_fmt(s['turns'])} | {_fmt(s['tool_calls'])} | {_fmt(s['failed_calls'])}"
            f" | {_fmt(s['repeated_calls'])} | {_fmt(s['verified'], 'pct')} |"
        )
    toolkits = [s for s in scores if s.get("toolkit") and s["toolkit"].get("items")]
    if toolkits:
        lines += [
            "",
            "## Toolkit usage",
            "",
            "| Configuration | Item | Trials using it | Calls (median) | Checks passed |",
            "|---|---|---:|---:|---|",
        ]
        usage = defaultdict(lambda: defaultdict(list))
        for s in toolkits:
            for item, data in s["toolkit"]["items"].items():
                usage[configuration(s)][item].append(data)
        for run, items in sorted(usage.items()):
            for item, data in sorted(items.items()):
                checks = defaultdict(list)
                for d in data:
                    for name, ok in d["checks"].items():
                        checks[name].append(ok)
                shown = ", ".join(f"{n} {sum(v)}/{len(v)}" for n, v in checks.items()) or "–"
                lines.append(
                    f"| {run} | {item} | {sum(1 for d in data if d['calls'])}/{len(data)}"
                    f" | {_fmt(_median([d['calls'] for d in data]))} | {shown} |"
                )
    judged = defaultdict(lambda: defaultdict(list))
    for s in scores:
        for verdict in s.get("judged", []):
            judged[verdict["judge_version"]][configuration(s)].append(verdict)
    for version, by_config in sorted(judged.items()):
        setup = "+".join(version.split("+")[:2])
        status = "calibrated" if calibrated.get(setup) else "provisional, not calibrated"
        lines += [
            "",
            f"## Rubric verdicts: {version} ({status})",
            "",
            "| Configuration | Trials judged | Items yes | Split (not counted) |",
            "|---|---:|---:|---:|",
        ]
        for config, verdicts in sorted(by_config.items()):
            yes = sum(v["yes"] for v in verdicts)
            counted = sum(v["counted"] for v in verdicts)
            split = sum(v["split"] for v in verdicts)
            lines.append(
                f"| {config} | {len(verdicts)} | {_fmt(yes / counted if counted else None, 'pct')}"
                f" | {split} |"
            )
    grounded = defaultdict(lambda: defaultdict(list))
    for s in scores:
        for item in s.get("grounded", []):
            grounded[item["evaluator"]][configuration(s)].append(item)
    for evaluator, by_config in sorted(grounded.items()):
        lines += [
            "",
            f"## Grounded evaluation: {evaluator}",
            "",
            "| Configuration | Trials | Strong/Acceptable | Trustworthy | "
            "vs Historical (B/C/W) | vs Fallback ref (B/C/W) | Major issues |",
            "|---|---:|---:|---:|---|---|---:|",
        ]
        for config, items in sorted(by_config.items()):
            n = len(items)
            good = sum(1 for i in items if i.get("overall_rating") in {"Strong", "Acceptable"})
            trust = sum(1 for i in items if i.get("trust_rating") == "Trustworthy")

            def _bcw(subset: list[dict]) -> str:
                if not subset:
                    return "–"
                b = sum(1 for i in subset if str(i.get("verdict")).startswith("setup_"))
                c = sum(1 for i in subset if i.get("verdict") == "comparable")
                w = sum(1 for i in subset if str(i.get("verdict")).startswith("historical_"))
                return f"{b} / {c} / {w}"

            hist_items = [
                i for i in items if i.get("verdict") and i.get("baseline_source") == "historical"
            ]
            fallback_items = [
                i for i in items if i.get("verdict") and i.get("baseline_source") != "historical"
            ]
            majors = sum(int(i.get("major_issues") or 0) for i in items)
            lines.append(
                f"| {config} | {n} | {_fmt(good / n if n else None, 'pct')}"
                f" | {_fmt(trust / n if n else None, 'pct')} | {_bcw(hist_items)}"
                f" | {_bcw(fallback_items)} | {majors} |"
            )
    errors = [s for s in scores if s["correctness"]["status"] == "infra_error"]
    if errors:
        lines += ["", "## Infrastructure errors (not scored)", ""]
        lines += [
            f"- {s['run']} / {s['trial']}: {s['correctness']['exception'] or 'no reward'}"
            for s in errors
        ]
    return "\n".join(lines) + "\n"
