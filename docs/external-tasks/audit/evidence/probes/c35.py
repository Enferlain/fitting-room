import torch
from torch import Tensor

@torch.library.custom_op("audit_probe::positions",mutates_args=())
def positions(x:Tensor)->Tensor:
    return x.nonzero().flatten()

@positions.register_fake
def _(x):
    return x.new_empty((torch.library.get_ctx().new_dynamic_size(),),dtype=torch.int64)

def fn(x):
    return positions(x)+1

print("torch",torch.__version__,torch.version.git_version)
compiled=torch.compile(fn,backend="aot_eager",fullgraph=True)
with torch._dynamo.config.patch(capture_dynamic_output_shape_ops=True):
    for x in (torch.tensor([0,0,0,0]),torch.tensor([0,3,0,5]),torch.tensor([1,1,1,1])):
        y=compiled(x)
        torch.testing.assert_close(y,fn(x))
        print(x.tolist(),y.tolist())
    print("opcheck",torch.library.opcheck(positions,(torch.tensor([1,0,2,0]),)))
