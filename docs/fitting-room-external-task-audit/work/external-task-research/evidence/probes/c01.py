from xdsl.dialects.builtin import ModuleOp
from xdsl.dialects.test import TestOp
from xdsl.ir import Block, Region
from xdsl.pattern_rewriter import PatternRewriter, PatternRewriteWalker, RewritePattern

def run(recursive, replace):
    grandchild = TestOp()
    child = TestOp(regions=[Region(Block([grandchild]))])
    owner = TestOp(regions=[Region(Block([child]))])
    sibling, replacement = TestOp(), TestOp()
    module = ModuleOp([owner, sibling])
    names = {owner: "owner", child: "child", grandchild: "grandchild", sibling: "sibling", replacement: "replacement"}
    visits = []
    class Pattern(RewritePattern):
        def match_and_rewrite(self, op, rewriter: PatternRewriter):
            visits.append(names[op])
            if op is owner:
                if replace:
                    rewriter.replace(op, [replacement])
                else:
                    rewriter.erase(op)
    walker = PatternRewriteWalker(Pattern(), apply_recursively=recursive)
    walker.rewrite_module(module)
    module.verify()
    print(recursive, replace, visits, [names[op] for op in module.body.block.ops])
for recursive in (False, True):
    for replace in (False, True):
        run(recursive, replace)
