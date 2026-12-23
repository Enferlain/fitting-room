# Explain mixed-output restat pruning and build-log removal in Ninja

Build Ninja from this source checkout (`python configure.py --bootstrap` produces `./ninja`), then run `python fixture.py ./ninja` against the built binary.

The fixture defines a single `restat = 1` generator rule (`generate`) driven by `input`, producing two outputs:
- `gen.h` (stable bytes across the edit), consumed by `use_header`;
- `generated.txt` (changes when `input` changes), consumed by `use_manifest`.

Across four fresh Ninja invocations (`cold`, `edit`, `warm_log_retained`, `warm_log_removed`), inspect both the executed edges and Ninja's source code under `src/` to determine:
1. Which edges execute in each of the four invocations.
2. Which downstream edge (if any) is pruned during `edit`, and what mechanism performs that pruning.
3. What a fresh Ninja process uses to decide whether `generate` is clean in `warm_log_retained`.
4. Which edges execute in `warm_log_removed` after `.ninja_log` is deleted, and why the producer and consumers are treated as dirty or clean.

Submit `answer.json` matching `answer-format.json`. Base answers on the executed graph and implementation rather than exact `-d explain` wording.
