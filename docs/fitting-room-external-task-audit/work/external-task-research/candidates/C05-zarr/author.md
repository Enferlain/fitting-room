# C05 · Author only

## Design and grading material

- **Contamination.** Medium. The public config patch and defaults are easy to retrieve. The synchronous-only omission and private request trace distinguish a memorized planner patch from a fix through the active call path.
- **Private transformation.** Omit the two explicit keyword arguments when the synchronous partial-shard loader calls `get_ranges_sync`. Leave sync dispatch, async forwarding and the planner unchanged. The store still uses valid defaults, making the regression invisible to value-only tests and to the original coalescing-configuration patch.
- **Hidden verifier · `new_test`.** Use an instrumented sync-capable store and the async peer with the same encoded bytes. Record index reads separately from data reads. Pick a partial selection touching separated chunks where tight limits split requests that the defaults merge. Test the gap and merged-span limits independently; also require permissive limits to merge eligible reads, verify bytes match and sample a full-shard control. Assert ranges and total bytes, with no timing threshold or cloud service.
- **Value and difficulty.** Medium. Performance diagnosis depends on tracing dispatch and proving amplification while output values remain valid. The likely patch is small after proving which caller dropped policy.

## Restore and contamination controls

- **Mutated base.** Yes, pin of public default branch in baseline
- **Pristine restoration.** Yes, for observable value and I/O behavior
- **Historical public patch.** No, original setting/async forwarding patch cannot repair sync caller omission
- **Semantic near-miss.** Forward only max span or only gap: fails the other independently held constraint

These are predictions about the authoring design. Run the controls after constructing the variant.
