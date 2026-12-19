from pathlib import Path
import sys
import triton
import triton.language as tl
from triton.compiler import ASTSource, compile
from triton.backends.compiler import GPUTarget

@triton.jit
def max_row(x,y,length:tl.constexpr,block:tl.constexpr):
    c=tl.arange(0,block)
    v=tl.load(x+c,c<length,other=-float("inf"))
    tl.store(y,tl.max(v,0))

src=ASTSource(max_row,signature={"x":"*fp32","y":"*fp32","length":"constexpr","block":"constexpr"},
              constexprs={"length":93,"block":128})
kernel=compile(src,target=GPUTarget("cuda",86,32),options={"num_warps":4})
dst=Path(sys.argv[1])
dst.mkdir(exist_ok=True)
for key in ["ttir","ttgir","llir","ptx"]:
    data=kernel.asm[key]
    (dst/f"max_row.{key}").write_text(data)
    print(key, len(data))
print("ptx target",[l for l in kernel.asm["ptx"].splitlines() if ".target" in l])
print("cubin bytes",len(kernel.asm["cubin"]))
