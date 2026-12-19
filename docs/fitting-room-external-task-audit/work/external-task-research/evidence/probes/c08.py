import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

with tempfile.TemporaryDirectory(prefix="ninja-audit-") as name:
    root=Path(name)
    (root/"build.ninja").write_text("""rule generate
  command = $python generate.py
  restat = 1
rule consume
  command = cp $in $out
build gen.h generated.txt: generate input
build use_header: consume gen.h
build use_manifest: consume generated.txt
default use_header use_manifest
""".replace("$python",sys.executable))
    (root/"generate.py").write_text("""from pathlib import Path
for path,value in [(Path('gen.h'),'stable'), (Path('generated.txt'),Path('input').read_text())]:
    if not path.exists() or path.read_text()!=value:
        path.write_text(value)
""")
    input_path=root/"input"
    input_path.write_text("v1")
    binary=str(Path(sys.argv[1]).resolve())
    def build(label):
        proc=subprocess.run([binary,"-d","explain","-v","-j1"],cwd=root,text=True,capture_output=True,check=True)
        print(label,"\n",proc.stdout,proc.stderr,sep="")
    build("cold")
    old=(root/"gen.h").stat().st_mtime_ns
    time.sleep(.025)
    input_path.write_text("v2")
    assert input_path.stat().st_mtime_ns>old
    build("edit")
    assert (root/"gen.h").stat().st_mtime_ns==old
    build("warm, log retained")
    (root/".ninja_log").unlink()
    build("warm, log removed")
