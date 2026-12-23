# Trace worksteal ownership across prefetch and donor crash

Two local workers (`A` and `B`) run under `--dist worksteal` over a six-item collection (`item0` through `item5`). The controller initially assigns pending indices `A = [0, 1, 2, 3]` and `B = [4]`, then calls `check_schedule()`.

Inspect the supplied `xdist` source under `src/xdist/` and run `python timeline_fixture.py` to examine three concrete branches:

1. **Prefetch race (`prefetch_race`):** Before processing the steal command, donor `A` has already prefetched index `2` into `nextitem_index`, leaving only `[3]` in its local `TestQueue`.
2. **Full steal (`full_steal`):** Donor `A` still has both requested indices `[2, 3]` in its local `TestQueue` when processing the steal command.
3. **Donor crash (`donor_crash`):** From the initial state after `check_schedule()`, donor `A` acknowledges completion of index `0` and then dies (`remove_node(A)`) before replying to the steal request.

Submit `answer.json` matching the exact schema and field descriptions in `answer-format.json`. Base every value and source path on the actual implementation in this snapshot rather than docstrings or general multiprocessing advice.
