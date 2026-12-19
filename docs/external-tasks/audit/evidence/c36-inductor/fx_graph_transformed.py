class <lambda>(torch.nn.Module):
    def forward(self, arg0_1: "Sym(s77)", arg1_1: "f32[s77, 8]", arg2_1: "f32[8, 5]"):
        # File: /workspace/scratch/3a78a18fbe20/research/audit-probes/c36.py:5 in fn, code: return (x.sin() + 1) @ w
        sin: "f32[s77, 8]" = torch.ops.aten.sin.default(arg1_1);  arg1_1 = None
        add: "f32[s77, 8]" = torch.ops.aten.add.Tensor(sin, 1);  sin = None
        mm: "f32[s77, 5]" = torch.ops.aten.mm.default(add, arg2_1);  add = arg2_1 = None
        return (mm,)
