# Podman trial writes, 2026-12-15

The largest repeatable cost in the hcom validation was copying warm
dependencies. On this WSL ext4 host those copies accounted for **70% of
the writes** in a representative trial. Reusing the dependencies already
saves compilation. The next step is to avoid copying them.

## What the journal measures

For the boot through 07:57:59 CET, before the probes, the rounded systemd
messages sum to 401.36 GiB. The same scopes total **405.80 GiB** using
the underlying byte counters. These are Linux block writes charged to
completed container scopes. They do not measure physical SSD wear, disk
space still in use, or all host-side writes. The separate non-systemd
activity remains unattributed here.

| Compose working directory | GiB from byte counters |
|---|---:|
| hcom | 228.46 |
| pytortch-backend-experiments | 107.69 |
| sd-scripts | 42.04 |
| data-processing | 27.18 |
| Other, including task checks | 0.43 |

Use the user journal for this rootless installation. Join the full ID in
`USER_UNIT=libpod-<id>.scope` on resource records (message ID
`ae8f7b866b0347b9af31fe1c80b127c0`) to `PODMAN_ID` on
`PODMAN_TYPE=container PODMAN_EVENT=create`. Sum `IO_METRIC_WRITE_BYTES`
once per scope. The Compose project working directory in `PODMAN_LABELS`
identifies the task. The generated Compose file paths identify the trial
directory, including for variants. Of 939 creates, 423 sidecars together
wrote 116 KiB. One CPU image invocation without a Compose directory
wrote 208 KiB, so assigning every byte to a named trial is unwarranted.

## Where a compact-late-follow run writes

All 58 oracle and 20 no-op validation runs had a retained Cargo log
listing only hcom as compiled. Median writes were 1,960.09 and
1,959.47 MiB respectively. The no-op still runs the verifier. All 78
Compose files mounted the snapshot, native seed, toolchain and shell
profile. None mounted an indexing toolkit. The separate read-only hcom
upstream triage controls also had a median around 1,389 MiB.

Controlled offline runs used the 1.0.3 snapshot, hcom 0.7.25, Rust
1.97.1, the existing clean dependency seed, the CPU image, two CPUs
and 4 GiB. We ran the main service directly through Podman Compose,
without an agent or Harbor sidecar. We applied the reference patch
and ran the task's own verifier. All three configurations passed all
12 checks. One run per configuration measures the scale of the effect.
It does not establish a timing distribution.

| Phase, MiB written | Current copies | Private overlays | Private overlays with incremental compilation off |
|---|---:|---:|---:|
| Copy repository | 10.85 | 10.85 | 10.85 |
| Prepare Cargo home | 602.38 | 0 | 0 |
| Prepare target directory | 774.52 | 0 | 0 |
| Apply reference | 0.30 | 0.30 | 0.30 |
| Build and run verifier | 571.86 | 572.06 | 243.87 |
| **Total** | **1,959.92** | **583.21** | **255.03** |

The current setup in `src/fitting_room/environments/podman.py` uses
`cp -a --reflink=auto`. The two copies alone wrote 1,376.90 MiB on
this host. A separate setup-only run reproduced both deltas. The
incremental directory occupied about 390 MiB after the default build.
Changing only the verifier environment to `CARGO_INCREMENTAL=0`
reduced total writes by another 328 MiB. The final result is still
above a 250 MB target. The logs occupied 16 KiB in these reference
runs. No codebase-memory process was needed to reproduce the pattern.

A fourth run split the verifier at the build boundary. With private
overlays and normal incremental settings, `cargo test --no-run` with
the probe injected wrote 562.31 MiB. The subsequent Cargo invocation
and 12 passing tests wrote 9.65 MiB. This includes Cargo bookkeeping
and verifier log writes. Treat it as a breakdown of the 572 MiB phase,
not an additional cost. An earlier diagnostic put `--no-run` after
the test argument separator and was excluded.

For each phase, flush the backing filesystem with
`sync -f /opt/fr-snapshot` on this single-filesystem layout, wait for
writeback, then subtract successive `wbytes` readings in
`/sys/fs/cgroup/io.stat` for the WSL disk. Check `file_dirty` and
`file_writeback` in `memory.stat` and compare the final total with
systemd. Flushing just the container's overlay root left hundreds of
MiB dirty in an exploratory run. Small residuals and metadata can
cross phase boundaries. Never sum directory sizes as a substitute.

Local evidence is under `work/io-tyi/`. The phase logs are `copy.log`,
`cow.log`, `noinc.log` and `compile.log`. The journal summaries are
`count.log` and `group.log`. Temporary build trees were removed.

## Other avoidable work

Five early Stage 5 setup failures wrote 19.75 GiB. Ten multi-output
planning setup failures wrote 37.51 GiB. Together these accounted for
53% of the pytortch-backend-experiments total. The first group predated
the package guard. The second needed a missing historical CubeCL checkout.
Both copied warmed native targets before failing. The adapted planning
controls used archived sources and had a 520 MiB median. They still
copy Cargo home. Check prerequisites once before launching repeats
(`fitting-room-yec`).

## Proposed rollout

1. Start with Cargo home and the shared Rust target path
   (`fitting-room-enj`). The prototype used Compose local volumes with
   driver options `type=overlay`, `device=overlay` and
   `o=lowerdir=<seed>,upperdir=<private>,workdir=<private-work>`.
   Set `volume.nocopy` and give every mount its own fresh upper and work
   directories on the same filesystem. Mount at the existing paths.
   The test verified overlay mounts and a disposable sentinel write left
   its lower file unchanged. Keep the repository copy. The short `:O`
   syntax previously became a writable bind through the API.
2. Verify concurrent isolation, a clean second trial, unchanged seed
   contents, and error and cancellation cleanup through Harbor before
   enabling this. Harbor's current `delete=false` runs Compose down
   without removing named volumes. The prototype explicitly removed its
   own volumes and requires separate cleanup of upper and work directories.
   Never mount a shared writable target. Mounting nested native targets
   can create directories in snapshots that predate the package.
3. Evaluate disabling incremental builds only for one-shot verifier work
   (`fitting-room-5e8`). An agent may already have compiled the project
   or may need several edit/build cycles. Test that case separately.
   The prototype changed no benchmark defaults.
