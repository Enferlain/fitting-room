import json
import sys
import threading
import _interpreters as interpreters

assert sys.version_info[:3] == (3, 14, 10)
initial_gil = sys._is_gil_enabled()
import mod_per_interpreter_gil as extension
after_gil = sys._is_gil_enabled()
assert initial_gil == after_gil == (sys.argv[1] == "gil")
assert extension.defined_PYBIND11_HAS_SUBINTERPRETER_SUPPORT

barrier = threading.Barrier(3, timeout=10)
owner = extension.internals_at()
observed = []
def worker():
    barrier.wait()
    observed.append(extension.internals_at())

threads = [threading.Thread(target=worker) for _ in range(2)]
for thread in threads:
    thread.start()
barrier.wait()
for thread in threads:
    thread.join(10)
assert observed == [owner, owner]

for _ in range(2):
    child = interpreters.create()
    try:
        result = interpreters.exec(child, f"""
import mod_per_interpreter_gil as child_extension
assert child_extension.internals_at() != {owner}
""")
        assert result is None, result
    finally:
        interpreters.destroy(child)
    assert extension.internals_at() == owner
print(json.dumps({"mode": sys.argv[1], "gil_before": initial_gil, "gil_after": after_gil,
                  "barrier_threads": len(observed), "child_lifecycles": 2}))
