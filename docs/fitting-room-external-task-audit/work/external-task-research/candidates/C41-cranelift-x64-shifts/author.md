# C41 · Author only

Keep scope to scalar i8/i16/i32/i64. Compare CLIF wrapping semantics for oversized counts with actual helper rules, immediate folding, signed versus logical right shift and register hardware behavior. Example i8 arithmetic shift of 0x81 by 8 must behave like shift by zero; by 9 gives the signed result of shift by one. Request a short CLIF artifact or independent modular arithmetic results and select stable observations, avoiding exact assembly register allocation. Treat the public shift filetest as a baseline rather than supplying its expected answer as the new fixture.

Proposed as clean-source investigation, design or new functionality. No injected regression or pristine-restore shortcut applies to this formulation.
