import torch
from torch._dynamo.utils import counters

def fn(x, w):
    return (x.sin() + 1) @ w

print("torch",torch.__version__,torch.version.git_version)
with torch._inductor.config.patch(force_disable_caches=True):
    for dynamic in (False,None):
        torch._dynamo.reset()
        counters.clear()
        compiled=torch.compile(fn,fullgraph=True,dynamic=dynamic)
        for n in (4,9,13,9):
            # Layout is stable across sizes; only the first dimension changes.
            x=torch.arange(n*8,dtype=torch.float32).reshape(n,8)*0.05
            w=torch.arange(8*5,dtype=torch.float32).reshape(8,5)*0.01
            y=compiled(x,w)
            torch.testing.assert_close(y,fn(x,w),rtol=1e-5,atol=1e-5)
            print(dynamic,n,list(y.shape),dict(counters["stats"]),flush=True)
