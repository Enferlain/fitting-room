"""Four-phase mixed-output restat fixture for a source-built Ninja binary."""

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def parse_edges(stdout: str) -> list[str]:
    edges = []
    for line in stdout.splitlines():
        if "generate.py" in line:
            edges.append("generate")
        elif "use_header" in line:
            edges.append("use_header")
        elif "use_manifest" in line:
            edges.append("use_manifest")
    return sorted(edges)


def run_fixture(binary: str) -> dict:
    binary = str(Path(binary).resolve())
    with tempfile.TemporaryDirectory(prefix="ninja-c08-") as name:
        root = Path(name)
        (root / "build.ninja").write_text(
            f"""rule generate
  command = {sys.executable} generate.py
  restat = 1
rule consume
  command = cp $in $out
build gen.h generated.txt: generate input
build use_header: consume gen.h
build use_manifest: consume generated.txt
default use_header use_manifest
"""
        )
        (root / "generate.py").write_text(
            """from pathlib import Path
for path, value in [(Path('gen.h'), 'stable'), (Path('generated.txt'), Path('input').read_text())]:
    if not path.exists() or path.read_text() != value:
        path.write_text(value)
"""
        )
        input_path = root / "input"
        input_path.write_text("v1")

        def build(label: str) -> dict:
            proc = subprocess.run(
                [binary, "-d", "explain", "-v", "-j1"],
                cwd=root,
                text=True,
                capture_output=True,
                check=True,
            )
            return {
                "label": label,
                "edges": parse_edges(proc.stdout),
                "stdout": proc.stdout,
                "stderr": proc.stderr,
                "gen_h_mtime_ns": (root / "gen.h").stat().st_mtime_ns,
                "input_mtime_ns": input_path.stat().st_mtime_ns,
            }

        cold = build("cold")
        old_gen_h = cold["gen_h_mtime_ns"]

        # Guarantee strict mtime ordering independent of coarse FS timers.
        time.sleep(0.05)
        input_path.write_text("v2")
        if input_path.stat().st_mtime_ns <= old_gen_h:
            bump = old_gen_h + 1_000_000_000
            os.utime(input_path, ns=(bump, bump))

        edit = build("edit")
        warm_retained = build("warm_log_retained")
        (root / ".ninja_log").unlink()
        warm_removed = build("warm_log_removed")
        return {
            "cold": cold,
            "edit": edit,
            "warm_log_retained": warm_retained,
            "warm_log_removed": warm_removed,
            "gen_h_mtime_unchanged_after_edit": edit["gen_h_mtime_ns"] == old_gen_h,
        }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(f"usage: {sys.argv[0]} /path/to/ninja")
    print(json.dumps(run_fixture(sys.argv[1]), indent=2))
