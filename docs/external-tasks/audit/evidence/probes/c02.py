import os
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import numpy as np
from tinygrad import Tensor, TinyJit
import tinygrad.codegen as cg
import tinygrad.engine.realize as real
import tinygrad.engine.jit as jit
from compile_observer import observe

count=Counter()
def seen(key,f):
    def wrapper(*a,**k):
        count[key]+=1
        return f(*a,**k)
    return wrapper

if __name__ == "__main__":
    values=[Tensor(np.arange(16,dtype=np.float32)+i).realize() for i in range(8)]
    # Create two different kernels without a dependency between either result.
    def kernels(x,y):
        a,b=(x+x).contiguous(),(y*y).contiguous()
        a.realize(b)
        return a,b
    jitted=TinyJit(kernels)
    worker_log=Path(os.environ["AUDIT_WORKER_LOG"])
    worker_log.write_text("")
    print("parent",os.getpid())
    with patch.object(real,"_compile_kernel",observe), patch.object(real,"exec_kernel",seen("dispatch",real.exec_kernel)), patch.object(real,"compile_linear",seen("normal_compile_entry",real.compile_linear)), patch.object(jit,"compile_linear",seen("jit_compile_entry",jit.compile_linear)):
        cg.to_program_cache.clear()
        cg.schedule_cache.clear()
        for name,fn,x,y in [
            ("cold",kernels,0,1),("warm",kernels,2,3),
            ("jit warmup",jitted,0,1),("jit capture",jitted,4,5),("jit replay",jitted,6,7)
        ]:
            count.clear()
            cg_before=len(cg.to_program_cache)
            before=len(worker_log.read_text().splitlines())
            a,b=fn(values[x],values[y])
            print(name,dict(count),"program entries",cg_before,len(cg.to_program_cache),
                  "compile workers",worker_log.read_text().splitlines()[before:])
            print("first values",a.numpy()[0].item(),b.numpy()[0].item())
