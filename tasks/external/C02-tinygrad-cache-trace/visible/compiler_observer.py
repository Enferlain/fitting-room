import json
import os

from tinygrad.engine.realize import _compile_kernel


def observe(task):
    line = json.dumps({"pid": os.getpid(), "task": task[0]}) + "\n"
    descriptor = os.open(os.environ["COMPILER_EVENTS"], os.O_WRONLY | os.O_APPEND)
    try:
        os.write(descriptor, line.encode())
    finally:
        os.close(descriptor)
    return _compile_kernel(task)
