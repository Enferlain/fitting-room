import os
from tinygrad.engine.realize import _compile_kernel as original
def observe(task):
    with open(os.environ["AUDIT_WORKER_LOG"],"a",encoding="utf-8") as f:
        print("compiler",os.getpid(),"task",task[0],file=f)
    return original(task)
