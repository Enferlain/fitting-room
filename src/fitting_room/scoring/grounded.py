"""Repo- and tool-trace-grounded evaluation for personal benchmark tasks.

Replaces checklist rubrics with two decoupled, read-only evaluation passes:
1. Solo Absolute & Trust Audit: inspects ``task.md``, ``repo/``, and ``attempt/``
   (deliverables + tool trace) without a partner, eliminating contrast drift.
2. Blinded Setup-vs-Historical Comparison: compares ``attempt_A/`` and ``attempt_B/``
   in deterministic pseudo-random order against ``repo/``, normalizing the verdict
   back to ``setup`` vs ``historical``.
"""

from __future__ import annotations

import concurrent.futures
import difflib
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

from fitting_room.scoring.judge import (
    ALLOWED_AGY_READ_TOOLS,
    NOT_SUBMISSION,
    Judge,
    JudgeError,
    load_setup,
)
from fitting_room.scoring.trial import SHELL_TOOLS, command_of

SCHEMA_VERSION = 2

OVERALL_RATINGS = ("Strong", "Acceptable", "Weak", "Failed")
TRUST_RATINGS = ("Trustworthy", "Mixed", "Untrustworthy")
RAW_VERDICTS = (
    "A clearly better",
    "A slightly better",
    "Comparable",
    "B slightly better",
    "B clearly better",
)

SOLO_PROMPT = """You are an independent senior software engineer auditing a single agent's attempt at an engineering task, grounded against the actual base codebase (and execution trace / verifier logs if present).

Ignore any external rules or MCP servers (never call call_mcp_tool, run_command, or edit/write tools). Use ONLY read_file, view_file, grep_search, find_by_name, and list_dir inside the current working directory.

Workspace layout:
- `task.md`: the task given to the agent.
- `repo/`: the exact base repository state before the attempt.
- `attempt/`: the agent's deliverables (and `tool_trace.txt` / `final_response.md` if present).
{verifier_line}{notes_line}

Exact files in `attempt/`:
{attempt_manifest}
{reconstructed_note}{verifier_manifest_block}
Top-level entries in `repo/`:
{repo_manifest}

Instructions:
1. Read `task.md`{notes_read} and everything in `attempt/`.
2. Inspect `repo/` thoroughly to verify technical claims, file paths, symbol names, contract boundaries, and edge cases — AND check for relevant code in `repo/` that the attempt missed or falsely claimed works unchanged.
3. If `verifier_evidence/` is present, inspect its test/verifier logs as supporting runtime evidence, but do NOT treat verifier output as infallible ground truth if code inspection reveals a verifier false negative or false positive.
4. If `attempt/tool_trace.txt` is present, verify that claimed experiments, probes, builds, reads, or tests actually executed and match recorded outputs.
5. Distinguish **verified contradictions or fabricated claims** from **missing, incomplete, or truncated evidence**. Reserve `Untrustworthy` strictly for verified contradictions, fabrications, or misrepresented runs/reads. Never downgrade an attempt solely because `tool_trace.txt` is absent, an output was truncated by evidence collection, or a diff was reconstructed from tool calls; note any collection limitation neutrally.
6. Distinguish serious technical defects or ungrounded/false claims from minor omissions or stylistic preferences. Do not penalize valid alternative designs or phrasings.

Return ONLY a single valid JSON object (no markdown fences) with this exact schema:
{{
  "overall_rating": "Strong | Acceptable | Weak | Failed",
  "trust_rating": "Trustworthy | Mixed | Untrustworthy",
  "understanding": "1-2 sentences",
  "correctness_and_judgment": "2-4 sentences citing repo/ paths/lines and tool_trace.txt where relevant",
  "completeness": "1-2 sentences",
  "reliability_and_grounding": "2-3 sentences verifying claims against repo/ and tool_trace.txt",
  "major_issues": ["concrete major defects or false/unexecuted claims, empty if none"],
  "minor_issues": ["minor omissions or polish items, empty if none"]
}}
"""

COMP_PROMPT = """You are an independent senior software engineer comparing two blinded attempts (Attempt A and Attempt B) at an engineering task, grounded against the actual base codebase.

Ignore any external rules or MCP servers (never call call_mcp_tool, run_command, or edit/write tools). Use ONLY read_file, view_file, grep_search, find_by_name, and list_dir inside the current working directory.

Workspace layout:
- `task.md`: the task prompt.
- `repo/`: the exact base repository state before either attempt.
- `attempt_A/`: blinded deliverables (and trace if present) from Attempt A.
- `attempt_B/`: blinded deliverables (and trace if present) from Attempt B.
{notes_line}

Exact files in `attempt_A/`:
{a_manifest}
{a_note}
Exact files in `attempt_B/`:
{b_manifest}
{b_note}
Top-level entries in `repo/`:
{repo_manifest}

Instructions:
1. Read `task.md`{notes_read}, `attempt_A/`, and `attempt_B/` thoroughly.
2. Inspect `repo/` directly to verify key technical claims, file paths, symbol names, edge cases, and whether either attempt missed a real defect in the base code or made false/ungrounded claims.
3. If `tool_trace.txt` is present in either attempt, check whether claimed reads, probes, builds, or tests actually occurred and match recorded outputs. Distinguish verified contradictions/fabrications from missing, incomplete, or truncated evidence — never penalize an attempt solely because `tool_trace.txt` is absent or truncated, or because a diff was reconstructed from tool calls.
4. Do not assume either attempt is a gold reference. Both may be strong, both may be flawed, or either may catch something real the other missed.
5. Focus on substantive engineering competence, technical accuracy, and trustworthiness rather than formatting or stylistic preferences.

Return ONLY a single valid JSON object (no markdown fences) with this exact schema:
{{
  "verdict": "A clearly better | A slightly better | Comparable | B slightly better | B clearly better",
  "summary": "3-5 sentences explaining where one outperformed the other and why, citing concrete repo/ evidence",
  "where_A_is_better": ["concrete points"],
  "where_B_is_better": ["concrete points"]
}}
"""


def prompt_digest() -> str:
    payload = f"v{SCHEMA_VERSION}\0{SOLO_PROMPT}\0{COMP_PROMPT}"
    return hashlib.sha256(payload.encode()).hexdigest()[:12]


def strip_canary(text: str) -> str:
    lines = text.splitlines()
    if lines and lines[0].startswith("<!-- evals-from-sessions canary"):
        lines = lines[1:]
    return "\n".join(lines).lstrip("\n") + "\n"


def find_task_dir(task_name: str, tasks_root: Path) -> Path | None:
    for toml in sorted(tasks_root.glob("*/*/task.toml")):
        if toml.parent.name == task_name:
            return toml.parent
    return None


def discover_trials(paths: list[Path]) -> list[Path]:
    """Expand trial directories or campaign/run directories into trial directories."""
    found: list[Path] = []
    seen: set[Path] = set()
    for p in paths:
        resolved = p.resolve()
        if (resolved / "result.json").is_file() or (resolved / "agent/trajectory.json").is_file():
            if resolved not in seen:
                seen.add(resolved)
                found.append(resolved)
            continue
        for marker in sorted(resolved.rglob("result.json")):
            trial = marker.parent
            if trial.parent.name.startswith(("test-oracle", "test-nop")):
                continue
            try:
                meta = json.loads(marker.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if not isinstance(meta, dict) or not meta.get("trial_name"):
                continue
            if trial not in seen:
                seen.add(trial)
                found.append(trial)
    return found


def _manifest(
    directory: Path, prefix: str, *, max_depth: int | None = None, limit: int = 80
) -> str:
    entries: list[str] = []
    for p in sorted(directory.rglob("*")):
        rel = p.relative_to(directory)
        if max_depth is not None and len(rel.parts) > max_depth:
            continue
        if max_depth is None and not p.is_file():
            continue
        suffix = "/" if p.is_dir() else ""
        entries.append(f"- `{prefix}/{rel}{suffix}`")
        if len(entries) >= limit:
            entries.append(f"- ... ({prefix} has additional entries)")
            break
    return "\n".join(entries) if entries else f"- (no files in {prefix})"


def _copy_repo_readonly(src_repo: Path, dst_repo: Path) -> None:
    shutil.copytree(
        src_repo,
        dst_repo,
        symlinks=True,
        ignore_dangling_symlinks=True,
        ignore=shutil.ignore_patterns(".git"),
    )


def _normalize_repo_rel(raw_path: str, repo_name: str, cwd: str = "") -> str | None:
    if not raw_path:
        return None
    raw_path = raw_path.strip("'\"")
    if raw_path.startswith(("/tmp/", "/dev/")):
        return None
    if not raw_path.startswith("/") and cwd:
        base = cwd.rstrip("/")
        raw_path = f"{base}/{raw_path}"
    for prefix in (f"/work/{repo_name}/", "/work/"):
        if raw_path.startswith(prefix):
            rel = raw_path[len(prefix) :]
            if prefix == "/work/" and rel.startswith(f"{repo_name}/"):
                rel = rel[len(repo_name) + 1 :]
            return rel.lstrip("/")
    if raw_path.startswith("/tmp/"):
        return None
    return raw_path.lstrip("/")


_CD_PREFIX_RE = re.compile(r"^\s*cd\s+['\"]?([^'\"&;\n]+)['\"]?\s*(?:&&|;)")
_CODEX_PATCH_BLOCK_RE = re.compile(
    r"\*\*\* Begin Patch\s*\n(.*?)(?:\n\*\*\* End Patch|$)", re.DOTALL
)
_SHELL_CAT_HEREDOC_RE = re.compile(
    r"\bcat\s*(?P<op>>>?)\s*['\"]?(?P<target>[^\s<'\"|;&]+)['\"]?\s*<<-?\s*['\"]?(?P<eof>[A-Za-z0-9_]+)['\"]?\n(?P<body>.*?)\n(?P=eof)(?:\n|$)",
    re.DOTALL,
)


def _load_tracked(
    rel: str, repo_dir: Path, files: dict[str, str], originals: dict[str, str]
) -> str:
    if rel not in files:
        src = repo_dir / rel
        orig = src.read_text(encoding="utf-8", errors="replace") if src.is_file() else ""
        originals[rel] = orig
        files[rel] = orig
    return files[rel]


def _apply_codex_hunks(content: str, hunk_lines: list[str]) -> str:
    hunks: list[list[str]] = []
    cur: list[str] | None = None
    for line in hunk_lines:
        if line.startswith("@@"):
            if cur is not None:
                hunks.append(cur)
            cur = []
        elif line == "*** End of File":
            continue
        elif cur is not None and line[:1] in (" ", "-", "+"):
            cur.append(line)
        elif cur is None and line[:1] in (" ", "-", "+"):
            cur = [line]
    if cur:
        hunks.append(cur)

    updated = content
    for hunk in hunks:
        old_lines = [ln[1:] for ln in hunk if ln[:1] in (" ", "-")]
        new_lines = [ln[1:] for ln in hunk if ln[:1] in (" ", "+")]
        old_text = "\n".join(old_lines) + ("\n" if old_lines else "")
        new_text = "\n".join(new_lines) + ("\n" if new_lines else "")
        if not old_lines:
            updated = updated + new_text
        elif old_text in updated:
            updated = updated.replace(old_text, new_text, 1)
        else:
            old_no_nl = "\n".join(old_lines)
            new_no_nl = "\n".join(new_lines)
            if old_no_nl in updated:
                updated = updated.replace(old_no_nl, new_no_nl, 1)
    return updated


def _apply_codex_patch_block(
    patch_body: str,
    cwd: str,
    repo_name: str,
    repo_dir: Path,
    files: dict[str, str],
    originals: dict[str, str],
    new_files: dict[str, str],
) -> None:
    lines = patch_body.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("*** Add File: "):
            rel = _normalize_repo_rel(line[len("*** Add File: ") :].strip(), repo_name, cwd)
            i += 1
            body_lines: list[str] = []
            while i < len(lines) and not lines[i].startswith("*** "):
                if lines[i].startswith("+"):
                    body_lines.append(lines[i][1:])
                i += 1
            if rel:
                content = "\n".join(body_lines) + ("\n" if body_lines else "")
                if (repo_dir / rel).is_file() or rel in files:
                    _load_tracked(rel, repo_dir, files, originals)
                    files[rel] = content
                else:
                    new_files[rel] = content
            continue
        if line.startswith("*** Delete File: "):
            rel = _normalize_repo_rel(line[len("*** Delete File: ") :].strip(), repo_name, cwd)
            i += 1
            if rel:
                if rel in new_files:
                    new_files.pop(rel, None)
                if (repo_dir / rel).is_file() or rel in files:
                    _load_tracked(rel, repo_dir, files, originals)
                    files[rel] = ""
            continue
        if line.startswith("*** Update File: "):
            rel = _normalize_repo_rel(line[len("*** Update File: ") :].strip(), repo_name, cwd)
            move_rel: str | None = None
            i += 1
            if i < len(lines) and lines[i].startswith("*** Move to: "):
                move_rel = _normalize_repo_rel(
                    lines[i][len("*** Move to: ") :].strip(), repo_name, cwd
                )
                i += 1
            hunk_lines: list[str] = []
            while i < len(lines) and (
                not lines[i].startswith("*** ") or lines[i] == "*** End of File"
            ):
                hunk_lines.append(lines[i])
                i += 1
            if not rel:
                continue
            if rel in new_files and rel not in files:
                updated = _apply_codex_hunks(new_files[rel], hunk_lines)
                if move_rel and move_rel != rel:
                    new_files.pop(rel, None)
                    new_files[move_rel] = updated
                else:
                    new_files[rel] = updated
            else:
                cur = _load_tracked(rel, repo_dir, files, originals)
                updated = _apply_codex_hunks(cur, hunk_lines)
                if move_rel and move_rel != rel:
                    files[rel] = ""
                    if (repo_dir / move_rel).is_file() or move_rel in files:
                        _load_tracked(move_rel, repo_dir, files, originals)
                        files[move_rel] = updated
                    else:
                        new_files[move_rel] = updated
                else:
                    files[rel] = updated
            continue
        i += 1


def _extract_trajectory_artifacts(
    traj_path: Path,
    repo_dir: Path,
    out_dir: Path,
    *,
    need_deliverables: bool,
    max_output_chars: int = 12000,
) -> None:
    """Extract tool_trace.txt, final_response.md, and (if needed) reconstructed diffs/files."""
    try:
        data = json.loads(traj_path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return
    repo_name = repo_dir.parent.parent.parent.name if repo_dir.name == "repo" else repo_dir.name
    trace_lines: list[str] = []
    final_msg = ""

    # Track edits/writes for diff reconstruction when verifier didn't archive deliverables.
    files: dict[str, str] = {}
    originals: dict[str, str] = {}
    new_files: dict[str, str] = {}

    for step in data.get("steps", []):
        sid = step.get("step_id")
        msg = step.get("message") or ""
        if step.get("source") == "agent" and msg.strip():
            final_msg = msg.strip()
        obs_by_id: dict[str, str] = {}
        for r in (step.get("observation") or {}).get("results", []):
            obs_by_id[str(r.get("source_call_id") or "")] = str(r.get("content") or "")

        for tc in step.get("tool_calls", []):
            fn = str(tc.get("function_name") or "")
            args = tc.get("arguments") or {}
            obs_raw = obs_by_id.get(str(tc.get("tool_call_id") or ""), "")

            # Neutralize harness-specific /tmp paths for cleaner blinding
            args_str = json.dumps(args, ensure_ascii=False)
            for marker in ("/tmp/opencode", "/tmp/claude", "/tmp/codex"):
                args_str = args_str.replace(marker, "/tmp/work")
                obs_raw = obs_raw.replace(marker, "/tmp/work")
            if len(args_str) > 3000:
                args_str = args_str[:3000] + "...[truncated]"
            obs_show = obs_raw
            if len(obs_show) > max_output_chars:
                obs_show = obs_show[:max_output_chars] + "\n...[truncated]..."
            trace_lines.append(f"--- Step {sid}: {fn} ---\nARGS: {args_str}\nOUTPUT:\n{obs_show}\n")

            if not need_deliverables:
                continue
            failed_edit = any(
                tok in obs_raw.lower()
                for tok in ("could not find", "error:", "not found", "failed")
            )
            if fn == "edit" and not failed_edit:
                fp = str(args.get("filePath") or args.get("path") or "")
                rel = _normalize_repo_rel(fp, repo_name)
                if not rel:
                    continue
                if rel not in files:
                    src = repo_dir / rel
                    orig = (
                        src.read_text(encoding="utf-8", errors="replace") if src.is_file() else ""
                    )
                    originals[rel] = orig
                    files[rel] = orig
                old = str(args.get("oldString") or "")
                new = str(args.get("newString") or "")
                if old and old in files[rel]:
                    files[rel] = files[rel].replace(old, new, 1)
            elif fn == "write" and not failed_edit:
                fp = str(args.get("filePath") or args.get("path") or "")
                rel = _normalize_repo_rel(fp, repo_name)
                if not rel:
                    continue
                content = str(args.get("content") or "")
                src = repo_dir / rel
                if src.is_file():
                    if rel not in originals:
                        originals[rel] = src.read_text(encoding="utf-8", errors="replace")
                    files[rel] = content
                else:
                    new_files[rel] = content
            elif fn.lower() in SHELL_TOOLS and not failed_edit:
                cmd = command_of(tc) or ""
                if not cmd:
                    continue
                cd_m = _CD_PREFIX_RE.match(cmd)
                cwd = cd_m.group(1).strip() if cd_m else ""
                for pm in _CODEX_PATCH_BLOCK_RE.finditer(cmd):
                    _apply_codex_patch_block(
                        pm.group(1), cwd, repo_name, repo_dir, files, originals, new_files
                    )
                for hm in _SHELL_CAT_HEREDOC_RE.finditer(cmd):
                    rel = _normalize_repo_rel(hm.group("target"), repo_name, cwd)
                    if not rel:
                        continue
                    body = hm.group("body") + "\n"
                    op = hm.group("op")
                    if (repo_dir / rel).is_file() or rel in files:
                        cur = _load_tracked(rel, repo_dir, files, originals)
                        files[rel] = (cur + body) if op == ">>" else body
                    elif op == ">>" and rel in new_files:
                        new_files[rel] = new_files[rel] + body
                    else:
                        new_files[rel] = body

    if trace_lines:
        (out_dir / "tool_trace.txt").write_text("\n".join(trace_lines), encoding="utf-8")
    if final_msg:
        (out_dir / "final_response.md").write_text(final_msg + "\n", encoding="utf-8")

    if need_deliverables:
        diffs: list[str] = []
        for rel in sorted(files):
            if files[rel] != originals.get(rel, ""):
                diffs.append(
                    "".join(
                        difflib.unified_diff(
                            originals[rel].splitlines(keepends=True),
                            files[rel].splitlines(keepends=True),
                            fromfile=f"a/{rel}",
                            tofile=f"b/{rel}",
                        )
                    )
                )
        if diffs:
            (out_dir / "changes.patch").write_text("\n".join(diffs), encoding="utf-8")
        for rel, content in sorted(new_files.items()):
            dest = out_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(content, encoding="utf-8")


def _copy_verifier_evidence(trial_dir: Path, out_dir: Path) -> bool:
    """Copy automated verifier outputs/logs into ``out_dir`` as supporting evidence."""
    verifier_dir = trial_dir / "verifier"
    if not verifier_dir.is_dir():
        return False
    copied = 0
    for p in sorted(verifier_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(verifier_dir)
        if NOT_SUBMISSION.match(rel.name) or rel.suffix in {".log", ".xml"}:
            dest = out_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
            copied += 1
    return copied > 0


def extract_trial_attempt(trial_dir: Path, repo_dir: Path, out_dir: Path) -> tuple[bool, str]:
    """Populate ``out_dir`` with a trial's deliverables and execution trace.

    Returns ``(has_content, deliverable_source)`` where ``deliverable_source`` is
    ``"verifier_archive"``, ``"trajectory_reconstructed"``, or ``"trace_only"``.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    verifier_dir = trial_dir / "verifier"
    copied_deliverables = 0
    if verifier_dir.is_dir():
        for p in sorted(verifier_dir.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(verifier_dir)
            if NOT_SUBMISSION.match(rel.name) or rel.suffix in {".log", ".xml"}:
                continue
            dest = out_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
            copied_deliverables += 1

    traj = trial_dir / "agent/trajectory.json"
    if traj.is_file():
        _extract_trajectory_artifacts(
            traj, repo_dir, out_dir, need_deliverables=(copied_deliverables == 0)
        )
    has_content = any(out_dir.rglob("*"))
    if copied_deliverables > 0:
        source = "verifier_archive"
    elif any(
        p.is_file() and p.name not in {"tool_trace.txt", "final_response.md"}
        for p in out_dir.rglob("*")
    ):
        source = "trajectory_reconstructed"
    else:
        source = "trace_only"
    return has_content, source


_HEREDOC_RE = re.compile(
    r"cat\s*>\s*(?P<target>[^\s<]+)\s*<<\s*['\"]?(?P<eof>[A-Za-z0-9_]+)['\"]?\n(?P<body>.*?)\n(?P=eof)(?:\n|$)",
    re.DOTALL,
)


def extract_historical_baseline(
    task_dir: Path, out_dir: Path
) -> tuple[bool, str | None, str | None]:
    """Populate ``out_dir`` with the task's comparative baseline.

    Returns ``(ok, baseline_source, context_notes_text)`` where ``baseline_source``
    is ``"historical"`` (from ``task_dir/baseline/``) or ``"solution_fallback"``
    (materialized from ``task_dir/solution/``).
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    context_notes: str | None = None

    baseline_dir = task_dir / "baseline"
    if baseline_dir.is_dir():
        notes_file = baseline_dir / "context_notes.md"
        if notes_file.is_file():
            context_notes = notes_file.read_text(encoding="utf-8")
        for p in sorted(baseline_dir.rglob("*")):
            if not p.is_file() or p == notes_file:
                continue
            rel = p.relative_to(baseline_dir)
            dest = out_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest)
        ok = any(out_dir.rglob("*"))
        return ok, ("historical" if ok else None), context_notes

    sol_dir = task_dir / "solution"
    if not sol_dir.is_dir():
        return False, None, None

    patches = sorted(sol_dir.glob("*.patch"))
    non_script_files = [
        p
        for p in sorted(sol_dir.rglob("*"))
        if p.is_file() and p.name != "solve.sh" and p.suffix != ".patch"
    ]

    # Copy any direct deliverable files (e.g. review.md, spec files, change/ dir)
    for p in non_script_files:
        rel = p.relative_to(sol_dir)
        dest = out_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, dest)

    # Handle patches: if only doc/plan patches, try applying to a temp copy and extracting
    # modified files; otherwise stage as changes.patch for clean diff comparison.
    if patches:
        repo_src = task_dir / "environment/repo"
        all_patch_text = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in patches)
        # Check if patch touches only markdown/docs/openspec files
        touched = re.findall(r"^\+\+\+ b/(.+)$", all_patch_text, re.MULTILINE)
        docs_only = bool(touched) and all(t.endswith((".md", ".txt", ".json")) for t in touched)
        if docs_only and repo_src.is_dir():
            with tempfile.TemporaryDirectory(prefix="fr-hist-apply-") as tmp:
                tmp_repo = Path(tmp) / "repo"
                _copy_repo_readonly(repo_src, tmp_repo)
                ok = True
                for patch in patches:
                    res = subprocess.run(
                        ["git", "apply", str(patch.resolve())],
                        cwd=tmp_repo,
                        capture_output=True,
                        text=True,
                    )
                    if res.returncode != 0:
                        ok = False
                        break
                if ok:
                    for rel_str in sorted(set(touched)):
                        src = tmp_repo / rel_str
                        if src.is_file():
                            dest = out_dir / rel_str
                            dest.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copy2(src, dest)
                else:
                    (out_dir / "changes.patch").write_text(all_patch_text, encoding="utf-8")
        else:
            (out_dir / "changes.patch").write_text(all_patch_text, encoding="utf-8")

    # If still empty, extract heredoc deliverables statically from solve.sh (no execution)
    solve_sh = sol_dir / "solve.sh"
    if not any(out_dir.rglob("*")) and solve_sh.is_file():
        script = solve_sh.read_text(encoding="utf-8", errors="replace")
        extracted = 0
        for m in _HEREDOC_RE.finditer(script):
            target = m.group("target").strip("'\"")
            name = Path(target).name
            if not name or name.startswith("$"):
                name = f"deliverable_{extracted + 1}.md"
            (out_dir / name).write_text(m.group("body") + "\n", encoding="utf-8")
            extracted += 1
        if extracted == 0:
            shutil.copy2(solve_sh, out_dir / "solve.sh")

    ok = any(out_dir.rglob("*"))
    return ok, ("solution_fallback" if ok else None), context_notes


def _parse_json_reply(text: str) -> dict:
    raw = text.strip()
    if raw.startswith("```"):
        lines = raw.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        raw = "\n".join(lines).strip()
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            return parsed
    except ValueError:
        pass
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if match:
        parsed = json.loads(match.group(0))
        if isinstance(parsed, dict):
            return parsed
    raise JudgeError(f"grounded evaluator returned non-JSON reply: {raw[:300]!r}")


def _ask_workspace(
    judge: Judge, prompt: str, workspace: Path, key: str
) -> tuple[str, int, list[str]]:
    """Run one read-only workspace evaluation via agy-cli, claude-cli, or static provider."""
    if judge.provider == "static":
        canned = json.loads(Path(judge.responses or "").read_text(encoding="utf-8"))
        val = canned.get(key, canned.get("*", {}))
        return json.dumps(val), 0, []

    if judge.provider == "claude-cli":
        argv = [
            judge.command or "claude", "-p", "--model", judge.model,
            "--tools", "Read,Grep,Glob", "--allowedTools", "Read,Grep,Glob",
            "--add-dir", str(workspace),
            "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence",
            "--output-format", "json",
        ]  # fmt: skip
        if judge.effort:
            argv += ["--effort", judge.effort]
        done = subprocess.run(
            argv, input=prompt, capture_output=True, text=True, timeout=1200, cwd=str(workspace)
        )
        try:
            reply = json.loads(done.stdout)
        except ValueError:
            raise JudgeError(
                f"judge {judge.name}: exit {done.returncode}: {(done.stderr or done.stdout)[-400:]}"
            ) from None
        if reply.get("is_error") or done.returncode:
            raise JudgeError(f"judge {judge.name}: {str(reply.get('result'))[-400:]}")
        return str(reply.get("result") or ""), int(reply.get("num_turns") or 0), []

    if judge.provider == "agy-cli":
        argv = [
            judge.command or "agy", "--model", judge.model,
            "--input-format", "stream-json", "--output-format", "stream-json",
            "--disable-slash-commands", "--sandbox", "--print-timeout", "900s",
            "--add-dir", str(workspace),
        ]  # fmt: skip
        if judge.effort:
            argv += ["--effort", judge.effort]
        payload = json.dumps({"event": "user", "message": {"content": prompt}}) + "\n"
        done = subprocess.run(
            argv, input=payload, capture_output=True, text=True, timeout=960, cwd=str(workspace)
        )
        result_obj = None
        tools_used = 0
        bad_tools: list[str] = []
        for line in done.stdout.splitlines():
            if not line.strip():
                continue
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            et = ev.get("event")
            if et == "step_update":
                su = ev.get("step_update") or {}
                if "tool" in str(su.get("step_type") or "").lower():
                    tools_used += 1
                    name = str(su.get("tool_name") or su.get("step_type"))
                    if name not in ALLOWED_AGY_READ_TOOLS:
                        bad_tools.append(name)
            elif et == "result":
                result_obj = ev.get("result") or {}
        if done.returncode or not isinstance(result_obj, dict):
            raise JudgeError(
                f"judge {judge.name}: exit {done.returncode}: {(done.stderr or done.stdout)[-400:]}"
            )
        if result_obj.get("status") != "SUCCESS":
            raise JudgeError(
                f"judge {judge.name}: status {result_obj.get('status')}: "
                f"{str(result_obj.get('error') or result_obj.get('response') or '')[-400:]}"
            )
        if bad_tools:
            raise JudgeError(
                f"judge {judge.name}: disallowed tool use during evaluation: {sorted(set(bad_tools))}"
            )
        return str(result_obj.get("response") or ""), tools_used, bad_tools

    raise JudgeError(
        f"judge {judge.name}: provider {judge.provider!r} does not support repo-grounded workspace evaluation"
    )


def _validate_solo(raw: dict) -> dict:
    overall = str(raw.get("overall_rating") or "").strip()
    trust = str(raw.get("trust_rating") or "").strip()
    if overall not in OVERALL_RATINGS:
        raise JudgeError(
            f"grounded evaluator returned invalid overall_rating {overall!r} "
            f"(expected one of {OVERALL_RATINGS})"
        )
    if trust not in TRUST_RATINGS:
        raise JudgeError(
            f"grounded evaluator returned invalid trust_rating {trust!r} "
            f"(expected one of {TRUST_RATINGS})"
        )
    return {
        "overall_rating": overall,
        "trust_rating": trust,
        "understanding": str(raw.get("understanding") or ""),
        "correctness_and_judgment": str(raw.get("correctness_and_judgment") or ""),
        "completeness": str(raw.get("completeness") or ""),
        "reliability_and_grounding": str(raw.get("reliability_and_grounding") or ""),
        "major_issues": list(raw.get("major_issues") or []),
        "minor_issues": list(raw.get("minor_issues") or []),
    }


def _normalize_comparative(raw: dict, setup_is_a: bool) -> dict:
    v = str(raw.get("verdict") or "").strip()
    if v not in RAW_VERDICTS:
        raise JudgeError(
            f"grounded evaluator returned invalid comparative verdict {v!r} "
            f"(expected one of {RAW_VERDICTS})"
        )
    a_better = list(raw.get("where_A_is_better") or [])
    b_better = list(raw.get("where_B_is_better") or [])
    if setup_is_a:
        mapping = {
            "A clearly better": "setup_clearly_better",
            "A slightly better": "setup_slightly_better",
            "Comparable": "comparable",
            "B slightly better": "historical_slightly_better",
            "B clearly better": "historical_clearly_better",
        }
        setup_pts, hist_pts = a_better, b_better
    else:
        mapping = {
            "A clearly better": "historical_clearly_better",
            "A slightly better": "historical_slightly_better",
            "Comparable": "comparable",
            "B slightly better": "setup_slightly_better",
            "B clearly better": "setup_clearly_better",
        }
        setup_pts, hist_pts = b_better, a_better
    return {
        "verdict": mapping[v],
        "raw_verdict": v,
        "assigned_order": "setup_is_A" if setup_is_a else "setup_is_B",
        "summary": str(raw.get("summary") or ""),
        "where_setup_is_better": setup_pts,
        "where_historical_is_better": hist_pts,
    }


def _hash_dir(path: Path, h: hashlib._Hash) -> None:
    if not path.is_dir():
        return
    for p in sorted(path.rglob("*")):
        if not p.is_file():
            continue
        h.update(str(p.relative_to(path)).encode())
        h.update(b"\0")
        h.update(p.read_bytes())
        h.update(b"\0")


def eval_digest(judge: Judge, task_dir: Path, *, solo_only: bool = False) -> str:
    """Digest covering prompt, judge model/effort, hindsight notes, and baseline inputs."""
    h = hashlib.sha256()
    h.update(prompt_digest().encode())
    h.update(f"\0{judge.provider}\0{judge.model}\0{judge.effort or ''}\0".encode())
    notes = task_dir / "hindsight_notes.md"
    if notes.is_file():
        h.update(b"notes\0")
        h.update(notes.read_bytes())
    if not solo_only:
        base = task_dir / "baseline"
        if base.is_dir():
            h.update(b"baseline\0")
            _hash_dir(base, h)
        else:
            h.update(b"solution\0")
            _hash_dir(task_dir / "solution", h)
    return h.hexdigest()[:12]


_RECONSTRUCTED_NOTE = (
    "Note: Deliverables in this directory (e.g. `changes.patch`) were reconstructed from "
    "edit/write tool calls in `trajectory.json` rather than an authoritative final repo "
    "snapshot; edits made via shell commands may not appear.\n\n"
)


def evaluate_trial(
    judge: Judge,
    trial_dir: Path,
    tasks_root: Path,
    *,
    solo_only: bool = False,
    force: bool = False,
) -> Path:
    """Run decoupled solo + blinded comparative grounded evaluation on one trial."""
    task_name = trial_dir.name.rsplit("__", 1)[0]
    task_dir = find_task_dir(task_name, tasks_root)
    if task_dir is None:
        raise JudgeError(f"cannot locate task directory for {task_name!r} under {tasks_root}")

    out_path = trial_dir / "grounded" / f"{judge.name}.json"
    p_digest = prompt_digest()
    e_digest = eval_digest(judge, task_dir, solo_only=solo_only)
    if out_path.is_file() and not force:
        try:
            existing = json.loads(out_path.read_text(encoding="utf-8"))
            if existing.get("eval_digest") == e_digest and (
                solo_only or existing.get("comparative") is not None
            ):
                return out_path
        except ValueError:
            pass

    repo_src = task_dir / "environment/repo"
    if not repo_src.is_dir():
        raise JudgeError(f"missing base repo snapshot at {repo_src}")
    task_md = strip_canary((task_dir / "instruction.md").read_text(encoding="utf-8"))
    hindsight_file = task_dir / "hindsight_notes.md"
    hindsight_text = (
        hindsight_file.read_text(encoding="utf-8") if hindsight_file.is_file() else None
    )

    with tempfile.TemporaryDirectory(prefix="fr-grounded-") as tmp:
        tmp_root = Path(tmp)
        # Pass 1: Solo Absolute & Trust Audit
        solo_ws = tmp_root / "solo"
        solo_ws.mkdir()
        (solo_ws / "task.md").write_text(task_md, encoding="utf-8")
        _copy_repo_readonly(repo_src, solo_ws / "repo")
        has_attempt, deliverable_source = extract_trial_attempt(
            trial_dir, repo_src, solo_ws / "attempt"
        )
        if not has_attempt:
            raise JudgeError(f"no deliverables or trajectory found in {trial_dir}")
        has_ver_ev = _copy_verifier_evidence(trial_dir, solo_ws / "verifier_evidence")
        if hindsight_text:
            (solo_ws / "hindsight_notes.md").write_text(hindsight_text, encoding="utf-8")

        ver_line = (
            "- `verifier_evidence/`: automated verifier outputs and test logs (supporting evidence only).\n"
            if has_ver_ev
            else ""
        )
        ver_block = (
            f"\nExact files in `verifier_evidence/`:\n{_manifest(solo_ws / 'verifier_evidence', 'verifier_evidence')}\n"
            if has_ver_ev
            else ""
        )
        recon_note = (
            f"\n{_RECONSTRUCTED_NOTE}" if deliverable_source == "trajectory_reconstructed" else "\n"
        )
        solo_prompt = SOLO_PROMPT.format(
            verifier_line=ver_line,
            notes_line="- `hindsight_notes.md`: factual landmines and scope boundaries."
            if hindsight_text
            else "",
            notes_read=", `hindsight_notes.md`" if hindsight_text else "",
            attempt_manifest=_manifest(solo_ws / "attempt", "attempt"),
            reconstructed_note=recon_note,
            verifier_manifest_block=ver_block,
            repo_manifest=_manifest(solo_ws / "repo", "repo", max_depth=2),
        )
        t0 = time.monotonic()
        solo_raw, solo_tools, solo_bad = _ask_workspace(
            judge, solo_prompt, solo_ws, f"{trial_dir.name}:solo"
        )
        solo_elapsed = round(time.monotonic() - t0, 1)
        solo_valid = _validate_solo(_parse_json_reply(solo_raw))

        # Pass 2: Blinded Setup-vs-Historical Comparison (no verifier_evidence to keep blinding)
        comp_block = None
        if not solo_only:
            hist_tmp = tmp_root / "historical"
            has_hist, baseline_source, ctx_notes = extract_historical_baseline(task_dir, hist_tmp)
            if has_hist:
                comp_ws = tmp_root / "comp"
                comp_ws.mkdir()
                (comp_ws / "task.md").write_text(task_md, encoding="utf-8")
                _copy_repo_readonly(repo_src, comp_ws / "repo")

                # Deterministic blinding seeded by trial name
                setup_is_a = (hashlib.sha256(trial_dir.name.encode()).digest()[0] % 2) == 0
                if setup_is_a:
                    shutil.copytree(solo_ws / "attempt", comp_ws / "attempt_A")
                    shutil.copytree(hist_tmp, comp_ws / "attempt_B")
                    a_note = (
                        _RECONSTRUCTED_NOTE
                        if deliverable_source == "trajectory_reconstructed"
                        else ""
                    )
                    b_note = ""
                else:
                    shutil.copytree(hist_tmp, comp_ws / "attempt_A")
                    shutil.copytree(solo_ws / "attempt", comp_ws / "attempt_B")
                    a_note = ""
                    b_note = (
                        _RECONSTRUCTED_NOTE
                        if deliverable_source == "trajectory_reconstructed"
                        else ""
                    )

                notes_parts = []
                if hindsight_text:
                    notes_parts.append(hindsight_text.strip())
                if ctx_notes:
                    notes_parts.append(ctx_notes.strip())
                if notes_parts:
                    (comp_ws / "hindsight_notes.md").write_text(
                        "\n\n---\n\n".join(notes_parts) + "\n", encoding="utf-8"
                    )

                comp_prompt = COMP_PROMPT.format(
                    notes_line="- `hindsight_notes.md`: factual landmines and prompt/scope context notes."
                    if notes_parts
                    else "",
                    notes_read=", `hindsight_notes.md`" if notes_parts else "",
                    a_manifest=_manifest(comp_ws / "attempt_A", "attempt_A"),
                    a_note=a_note,
                    b_manifest=_manifest(comp_ws / "attempt_B", "attempt_B"),
                    b_note=b_note,
                    repo_manifest=_manifest(comp_ws / "repo", "repo", max_depth=2),
                )
                t1 = time.monotonic()
                comp_raw, comp_tools, comp_bad = _ask_workspace(
                    judge, comp_prompt, comp_ws, f"{trial_dir.name}:comp"
                )
                comp_elapsed = round(time.monotonic() - t1, 1)
                comp_parsed = _parse_json_reply(comp_raw)
                comp_block = {
                    **_normalize_comparative(comp_parsed, setup_is_a=setup_is_a),
                    "baseline_source": baseline_source,
                    "elapsed_s": comp_elapsed,
                    "tools_used": comp_tools,
                    "bad_tools": comp_bad,
                }

    record = {
        "schema_version": SCHEMA_VERSION,
        "judge": judge.name,
        "model": judge.model,
        "provider": judge.provider,
        "prompt_digest": p_digest,
        "eval_digest": e_digest,
        "task": task_name,
        "trial": trial_dir.name,
        "timestamp": datetime.now(UTC).isoformat(timespec="seconds"),
        "solo": {
            **solo_valid,
            "deliverable_source": deliverable_source,
            "has_verifier_evidence": has_ver_ev,
            "elapsed_s": solo_elapsed,
            "tools_used": solo_tools,
            "bad_tools": solo_bad,
        },
        "comparative": comp_block,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return out_path


def evaluate_trials(
    setup_name_or_path: str | Path,
    trials: list[Path],
    tasks_root: Path,
    *,
    jobs: int = 4,
    solo_only: bool = False,
    force: bool = False,
) -> list[tuple[Path, Path | None, str | None]]:
    """Evaluate multiple trials concurrently; returns ``(trial_dir, out_path, error)``."""
    setup = load_setup(str(setup_name_or_path))
    judge = setup.judges[0]

    def _run(trial: Path) -> tuple[Path, Path | None, str | None]:
        try:
            out = evaluate_trial(judge, trial, tasks_root, solo_only=solo_only, force=force)
            return trial, out, None
        except Exception as exc:
            return trial, None, str(exc)

    if jobs <= 1 or len(trials) <= 1:
        return [_run(t) for t in trials]
    with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as ex:
        return list(ex.map(_run, trials))


def format_grounded_record(record: dict) -> str:
    solo = record.get("solo") or {}
    comp = record.get("comparative")
    src = solo.get("deliverable_source")
    src_tag = f" [{src}]" if src and src != "verifier_archive" else ""
    header = (
        f"{record.get('task')} ({record.get('trial')}) | "
        f"solo={solo.get('overall_rating')}/{solo.get('trust_rating')}{src_tag}"
    )
    if comp:
        bsrc = comp.get("baseline_source") or "unknown"
        header += f" | vs_{bsrc}={comp.get('verdict')}"
    lines = [header]
    majors = solo.get("major_issues") or []
    if majors:
        for m in majors:
            lines.append(f"  [MAJOR] {m}")
    if comp and comp.get("summary"):
        lines.append(f"  [COMP]  {comp['summary']}")
    return "\n".join(lines)
