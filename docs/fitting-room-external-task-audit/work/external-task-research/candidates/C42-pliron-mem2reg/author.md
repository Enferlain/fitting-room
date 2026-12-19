# C42 · Author only

Compose a novel two-slot trace with an outer initial value, one writing branch, one untouched branch, a later merged read and a second slot with an intervening region operation that disallows promotion. Ground the case in implementable existing fixture dialects and choose a main/test branch whose join is really modeled. Grade pruned SSA, block arguments rather than phi instructions, branch interfaces and carries including the unchanged incoming value, dominance and non-promotable uses. Verify before/after IR and functional results where fixture supports execution. Public #320 explains machinery but yields no concrete trace for this fixture.

Proposed as clean-source investigation, design or new functionality. No injected regression or pristine-restore shortcut applies to this formulation.
