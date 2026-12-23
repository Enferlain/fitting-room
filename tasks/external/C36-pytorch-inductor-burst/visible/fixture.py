"""CPU Inductor compile-burst fixture with isolated debug/cache dirs."""

import json
import os
import tempfile
from pathlib import Path


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="c36-inductor-") as tmp:
        debug_dir = Path(tmp) / "debug"
        cache_dir = Path(tmp) / "cache"
        debug_dir.mkdir()
        cache_dir.mkdir()
        os.environ["TORCH_COMPILE_DEBUG"] = "1"
        os.environ["TORCH_COMPILE_DEBUG_DIR"] = str(debug_dir)
        os.environ["TORCHINDUCTOR_CACHE_DIR"] = str(cache_dir)

        import torch
        from torch._dynamo.utils import counters

        def fn(x, w):
            return (x.sin() + 1) @ w

        report: dict = {
            "torch_version": torch.__version__,
            "git_version": torch.version.git_version,
            "policies": {},
            "eager_parity_passed": True,
        }
        with torch._inductor.config.patch(force_disable_caches=True):
            for dynamic in (False, None):
                torch._dynamo.reset()
                counters.clear()
                compiled = torch.compile(fn, fullgraph=True, dynamic=dynamic)
                rows = []
                for n in (4, 9, 13, 9):
                    x = torch.arange(n * 8, dtype=torch.float32).reshape(n, 8) * 0.05
                    w = torch.arange(8 * 5, dtype=torch.float32).reshape(8, 5) * 0.01
                    y = compiled(x, w)
                    torch.testing.assert_close(y, fn(x, w), rtol=1e-5, atol=1e-5)
                    stats = dict(counters["stats"])
                    rows.append(
                        {
                            "n": n,
                            "output_shape": list(y.shape),
                            "calls_captured": stats.get("calls_captured", 0),
                            "unique_graphs": stats.get("unique_graphs", 0),
                        }
                    )
                report["policies"][f"dynamic_{dynamic}"] = rows

        # Print generated wrapper files found in debug_dir without truncating the call() body.
        wrappers = sorted(str(p) for p in debug_dir.rglob("output_code.py"))
        report["output_code_files"] = [
            {"path": p, "content": Path(p).read_text()} for p in wrappers[:2]
        ]
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
