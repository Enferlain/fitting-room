import argparse
from collections import Counter
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


def measure(parallel):
    os.environ.update(DEV="CPU:X86", SCACHE="1", PARALLEL=str(parallel), CACHELEVEL="0")
    import numpy as np
    from tinygrad import Tensor, TinyJit
    import tinygrad.codegen as codegen
    import tinygrad.engine.jit as jit
    import tinygrad.engine.realize as realize
    from compiler_observer import observe
    from tinygrad.uop.ops import Ops, PatternMatcher, UPat

    class ScheduleEvents(dict):
        def get(self, key, default=None):
            counters["schedule_hits" if key in self else "schedule_misses"] += 1
            return super().get(key, default)

    def counted(key, function):
        def wrapped(*args, **kwargs):
            counters[key] += 1
            return function(*args, **kwargs)
        return wrapped

    def kernels(x, y):
        a, b = (x + x).contiguous(), (y * y).contiguous()
        a.realize(b)
        return a, b

    values = [Tensor(np.arange(16, dtype=np.float32) + i).realize() for i in range(14)]
    counters = Counter()
    emitted = []
    jitted = TinyJit(kernels)
    phases = [("cold", kernels, 0), ("warm", kernels, 2)]
    if not parallel:
        phases.extend([("drop_schedule", kernels, 4), ("drop_programs", kernels, 6)])
    phases.extend([("jit_warmup", jitted, 8), ("jit_capture", jitted, 10), ("jit_replay", jitted, 12)])

    with TemporaryDirectory() as folder:
        log = Path(folder) / "workers.jsonl"
        log.touch()
        os.environ["COMPILER_EVENTS"] = str(log)
        with (patch.object(codegen, "schedule_cache", ScheduleEvents()),
              patch.object(realize, "_compile_kernel", observe),
              patch.object(realize, "exec_kernel", counted("dispatches", realize.exec_kernel)),
              patch.object(realize, "compile_linear", counted("normal_entries", realize.compile_linear)),
              patch.object(jit, "compile_linear", counted("jit_entries", jit.compile_linear))):
            codegen.to_program_cache.clear()
            matcher = PatternMatcher([(UPat(Ops.CALL, name="call"), codegen.lower_sink_to_linear)])
            with patch.object(codegen, "pm_schedule", matcher):
                for name, function, index in phases:
                    if name == "drop_schedule":
                        codegen.schedule_cache.clear()
                    elif name == "drop_programs":
                        codegen.to_program_cache.clear()
                    counters.clear()
                    position = log.stat().st_size
                    a, b = function(values[index], values[index + 1])
                    with log.open() as stream:
                        stream.seek(position)
                        workers = [json.loads(line) for line in stream]
                    emitted.append({
                        "phase": name,
                        **{name: counters[name] for name in (
                            "schedule_hits", "schedule_misses", "normal_entries", "jit_entries", "dispatches"
                        )},
                        "program_jobs": len(workers),
                        "compile_location": ("none" if not workers else "parent" if
                                             all(event["pid"] == os.getpid() for event in workers) else "worker"),
                        "first_values": [int(a.numpy()[0]), int(b.numpy()[0])],
                    })
    return emitted


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--parallel", type=int, choices=(0, 2), required=True)
    print(json.dumps(measure(parser.parse_args().parallel), indent=2))
