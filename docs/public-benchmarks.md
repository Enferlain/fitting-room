# Connecting existing public benchmarks

Status: plan, not started (fitting-room-kap.65).

The benchmark's own tasks come from the user's sessions and from ported external
repositories. Existing public benchmarks such as Terminal-Bench 2.x and SWE-style
sets add a reference point. Running them through fitting-room puts the same
model × harness configurations on familiar tasks too. Harbor already distributes
many of them: `uv run harbor dataset list` shows the registry.

## How it should work

1. **Pin the dataset.** Download it by name and digest
   (`harbor dataset download <name>@sha256:...`) into a gitignored directory, and
   record the name and digest in each trial's provenance, like a task version.
2. **Add an image-task environment path.** Registry tasks ship their own
   Dockerfile or image. `FrPodmanEnvironment` accepts only the prebuilt base image,
   on purpose, so these tasks need their own path:
   - pull or build each image once into a local image store, with GC, never per
     trial;
   - keep the same egress allowlist and private writable caches as other trials;
   - never put caches into image layers (see the docker-disk memory; one past
     mistake cost about 170 GB).
3. **Check harness compatibility per image.** Our pinned harness installs are
   mounted into the base image. A foreign image may lack the libraries or tools a
   harness needs. Run one control per image family with each harness before
   scaling, as for any new environment
   ([trial writes](trial-writes.md#before-scaling-a-task-or-benchmark)).
4. **Keep a separate track.** Public tasks are likely in model training data.
   Report them as their own track, never merged with the personal or external tasks
   into one score, and say so in the report.
5. **Run a subset.** Pick a stratified subset (by category and difficulty) to bound
   cost. Run more only where the numbers stay noisy.
6. **Scoring needs nothing new.** Their verifiers write `reward.txt` or
   `reward.json`, which `outcomes.py`, `fr score` and `fr report` already read. They
   carry no rubrics, so `fr judge` is not involved.

## Before starting

- Decide which benchmarks and which subset.
- Measure the image sizes and the disk budget.
- Run one control per image family with each harness.
