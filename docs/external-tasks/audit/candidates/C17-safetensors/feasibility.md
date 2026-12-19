# C17 feasibility

**Canonical setup.** For source investigation, Linux plus the checkout and optionally CPU Torch to inspect unrelated CPU behavior. Running the same prefetch path needs compatible CUDA Torch and a supported GPU. Reserve hardware-dependent validation for a dedicated environment.

**Baseline slice.** Source and public patch inspection. CUDA prefetch remained source-verified only

**Audit observation.** Keep the source-grounded Python/Rust ownership investigation, but require a supported NVIDIA setup before grading CUDA races or ordering. The public borrow-fix description gives one answer component away. C04 offers verified CPU boundary coverage first and C47 covers a distinct GPU runtime boundary.
