from pathlib import Path

from typer.testing import CliRunner

from fitting_room.cli import app
from fitting_room.tasks.coverage import collect, report

TAGS = {
    "track": "external",
    "repo": "upstream",
    "title": "A task",
    "pattern": "investigation",
    "domains": ["agent-infra"],
    "languages": ["python"],
    "env": "cpu",
    "setup": 2,
    "grading": "checkable_answer",
    "evidence": "probed",
    "status": "pilot",
}


def toml_value(v) -> str:
    if isinstance(v, list):
        return "[" + ", ".join(toml_value(x) for x in v) + "]"
    if isinstance(v, int):
        return str(v)
    return f'"{v}"'


def entry(table: str, **fields) -> str:
    return f"[{table}]\n" + "".join(f"{k} = {toml_value(v)}\n" for k, v in fields.items())


def register(tmp_path: Path, *entries: dict) -> Path:
    path = tmp_path / "candidates.toml"
    path.write_text("\n".join(entry("[task]", **e) for e in entries))
    return path


def task(tmp_path: Path, rel: str, coverage: dict | None) -> Path:
    d = tmp_path / "tasks" / rel
    d.mkdir(parents=True)
    body = '[task]\nname = "fr/x"\n\n[metadata]\nrepo = "x"\n'
    if coverage is not None:
        body += "\n" + entry("metadata.coverage", **coverage)
    (d / "task.toml").write_text(body)
    return d


def test_missing_field_is_skipped(tmp_path):
    reg = register(tmp_path, {**TAGS, "id": "C01"}, {"id": "C02", **{**TAGS, "pattern": None}})
    reg.write_text(reg.read_text().replace('pattern = "None"\n', ""))
    cov = collect(None, reg)
    assert [e["id"] for e in cov.entries] == ["C01"]
    assert cov.skipped == [("C02", ["pattern"])]
    assert "_Skipped C02: missing pattern._" in report(cov)


def test_unknown_domain_warns_and_counts(tmp_path):
    reg = register(tmp_path, {**TAGS, "id": "C01", "domains": ["robotics"]})
    cov = collect(None, reg)
    assert cov.warnings == ["C01 unknown domain 'robotics' (counted anyway)"]
    out = report(cov)
    assert "| robotics |" in out and "I:0 E:1" in out


def test_dropped_and_lead_not_counted(tmp_path):
    reg = register(
        tmp_path,
        {**TAGS, "id": "C01"},
        {**TAGS, "id": "C02", "status": "dropped"},
        {**TAGS, "id": "C03", "status": "lead"},
    )
    out = report(collect(None, reg))
    assert out.startswith("# Coverage: 0 internal, 1 live external (2 dropped/lead not counted)")
    assert "C02" not in out and "C03" not in out


def test_authored_candidate_counted_once(tmp_path):
    reg = register(tmp_path, {**TAGS, "id": "C45"}, {**TAGS, "id": "C48"})
    authored = task(tmp_path, "external/c45", {**TAGS, "id": "C45", "status": "active"})
    task(tmp_path, "repo/untagged", None)
    task(tmp_path, "repo/untagged/environment/repo/nested", {**TAGS, "id": "SNAP"})
    cov = collect(tmp_path / "tasks", reg)
    assert sorted(e["id"] for e in cov.entries) == ["C45", "C48"]
    assert cov.authored == [("C45", str(authored))]
    assert [Path(p).name for p in cov.untagged] == ["untagged"]
    out = report(cov)
    assert "C45 is authored as" in out and "1 tasks have no [metadata.coverage]" in out
    assert "(active)" not in out  # statuses appear only in gap lists
    assert "C45 (probed, active), C48 (probed, pilot)" in report(cov, min_internal=1)


def test_source_filler_marked_below_fill_rule(tmp_path):
    reg = register(
        tmp_path,
        {**TAGS, "id": "C01", "evidence": "source"},
        {**TAGS, "id": "C02", "evidence": "probed"},
        {**TAGS, "id": "C03", "evidence": "adjacent"},
    )
    gap = next(
        line
        for line in report(collect(None, reg)).splitlines()
        if line.startswith("- **agent-infra")
    )
    assert gap == (
        "- **agent-infra / investigation** (internal 0): C02 (probed, pilot), "
        "C03 (adjacent, pilot; below fill rule), C01 (source, pilot; below fill rule)"
    )


def test_internal_task_fills_cell(tmp_path):
    reg = register(tmp_path, {**TAGS, "id": "C01"})
    task(tmp_path, "repo/t", {**TAGS, "id": "I-repo-1", "track": "internal"})
    cov = collect(tmp_path / "tasks", reg)
    assert "_No gaps that external candidates could fill._" in report(cov)
    assert "- **agent-infra / investigation**" in report(cov, min_internal=2)


def test_cli_grid(tmp_path):
    reg = register(tmp_path, {**TAGS, "id": "C01", "domains": ["robotics"]})
    result = CliRunner().invoke(
        app, ["tasks", "grid", "--tasks-dir", str(tmp_path / "none"), "--register", str(reg)]
    )
    assert result.exit_code == 0
    assert result.stdout.startswith("# Coverage: 0 internal, 1 live external")
    assert "warning: C01 unknown domain" in result.stderr
