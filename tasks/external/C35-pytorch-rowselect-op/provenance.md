# C35 · Shared symbolic row count

External task from the 2026-11-20 audit, authored in batch 01 on 2026-11-21 and
validated there under Bubblewrap with CPython 3.12.14 and PyTorch 2.15.0+cpu (git
d0f2af8b). The snapshot is the author-written `rowselect` package only, with
digests identical to the batch-01 staging record. The hidden verifier checks the
dispatcher registration, one unbacked symbolic row count shared by both outputs,
layout, aliasing, kernel reachability, strided reads, values and `opcheck`.
Earlier results count as provenance only.
