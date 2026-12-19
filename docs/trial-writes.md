# Podman trial writes, 2026-12-15

The largest repeatable cost in the hcom validation was copying warm
dependencies. On this WSL ext4 host those copies accounted for **70% of
the writes** in a representative trial. Reusing the dependencies already
saves compilation. The runner now uses private overlays for these caches.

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

### Cross-check short trials against the parent cgroup

Short-lived containers can disappear before their final journal counters
reflect all writeback. On Dec 17 from 00:30:56 to 00:32:16 CET, the
rootless Podman parent slice on this host gained about **844 MiB** on
the WSL disk. Nine N11 variant main containers completed in that window.
Their individual counters summed to **272.73 MiB**. Five reported zero,
one reported 4 KiB and three reported about 91 MiB each. Including
other completed container scopes (an overlapping smoke and quality
check) brought the journal total to **421 MiB**. The parent change was
consistent with roughly one checkout per variant plus other activity.
These counters cover different lifetimes. They cannot establish which
process wrote the difference. The separate non-systemd cgroup gained
about 160 MiB in that interval.

On a cgroup v2 host, while a trial is running, get the parent from its
full main container ID in `id`. Sample before the workload and again
after teardown and writeback. Check the device on each boot.

```sh
device=$(findmnt -rn -o MAJ:MIN -T "$PWD")
scope=$(systemctl --user show -p ControlGroup --value "libpod-${id}.scope")
test -n "$scope" || exit 1
parent="/sys/fs/cgroup${scope%/*}"
for group in "$parent" /sys/fs/cgroup/non-systemd; do
    printf '%s ' "$group"
    awk -v dev="$device" '$1 == dev {print}' "$group/io.stat"
done
```

Record changes in `wbytes` for the same paths and device. An absent
line is an unknown reading. Avoid summing parent and child counters.
For overlapping runs record the interval and other active work. A low
journal count alone cannot clear a suspected regression. Check the
snapshot size, live mounts and compiler log too. Some Podman helpers
outlive their containers. On this host the observed conmon exec helpers
had `--exit-delay 300`. Check their I/O and lifetime before assuming
that process count implies ongoing bulk writes.

Check host indexers separately, even in trials with no indexing toolkit.
For example, on Dec 17 the host codebase-memory daemon ran inside
`hermes-agent.service`. Compare its Git watcher events and index file
modification times with tracked edits, then sample the service cgroup
during a quiet interval. Service counters include its other processes.
A burst after editing a tracked file and a loop with unchanged inputs
need different investigations.

On this host automatic reindexing was disabled globally on Dec 17.
`codebase-memory-mcp config set auto_watch false` releases active watches
without interrupting connected clients. The companion setting
`codebase-memory-mcp config set watcher_enabled false` keeps the poller
off at the next daemon start. Initial indexing for new projects is still
enabled. Check `index_status` and refresh changed projects manually with
`index_repository` before relying on the graph. These are host settings,
not prerequisites for benchmark participants.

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

| Phase, MiB written | Original copies | Private overlays | Private overlays with incremental compilation off |
|---|---:|---:|---:|
| Copy repository | 10.85 | 10.85 | 10.85 |
| Prepare Cargo home | 602.38 | 0 | 0 |
| Prepare target directory | 774.52 | 0 | 0 |
| Apply reference | 0.30 | 0.30 | 0.30 |
| Build and run verifier | 571.86 | 572.06 | 243.87 |
| **Total** | **1,959.92** | **583.21** | **255.03** |

The former setup in `src/fitting_room/environments/podman.py` used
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
controls used archived sources and had a 520 MiB median. Those runs still
copied Cargo home. Check prerequisites once before launching repeats
(`fitting-room-yec`).

## What changed

Two concurrent Harbor oracle trials on this host wrote **582.88 and
582.89 MiB** in their main scopes. Both passed all 12 checks. A subsequent nop wrote
583.01 MiB and correctly failed five checks with no setup error. The SHA-256
digest over all regular file paths and contents in the two hcom seed
trees matched before and after. No volumes or private build trees remained.
An additional synthetic Harbor fixture used the real pytortch dependencies
with a marker-writing build script. Two starts saw fresh Cargo, native and
bridge targets. A failing build and cancellation during setup also cleaned
up. This fixture checks mounts and lifetime, not a full CUDA build.

The runner now creates a local Podman overlay volume per writable cache.
Each gets a fresh name, upper and work directory. Compose uses
`volume.nocopy`. Setup checks the live mount against the expected paths
before any task command. A missing overlay fails setup. The read-only
snapshot still gets copied so normal Git edits work. The runner checks
the native package before creating nested mounts, rejects paths that
would hide snapshot content, and catches the historical build script
that needs a pinned nested CubeCL checkout before scheduling repeats.

Harbor runs Compose down without deleting images. The runner removes only
its own unused volumes and then their temporary directories. After a hard
kill or a failed teardown, compare `podman ps -a`, `podman volume ls` and
`podman volume inspect NAME` with that trial's `*.compose.json`. Check
the exact volume name and upper/work paths. Resolve any container still
using the volume before removing it with `podman volume rm NAME`. Only
after all that trial's volumes are gone may its matching `.fr-cache-*`
directory be removed. Never force removal, delete the lower directory,
or prune unrelated resources.

## Before scaling a task or benchmark

1. **Keep the starting state small.** Exclude generated trees, indexes,
   build products and unused evidence at materialization. Check tracked
   file count and size. Include only fixtures the task needs. Check for
   missing submodules, pins and offline dependencies on the canonical
   environment before requesting repeats.
2. **Share immutable inputs.** Warm dependencies once per repo. Remove
   first-party build outputs that could reveal a newer solution. Mount
   tools and models read-only. For writable caches use verified private
   overlays. Avoid bulk copies, including reflink-auto on ext4, and
   shared writable caches. Never rely on Podman's short `:O` through the
   Compose API. Keep builds out of planning tasks unless needed for the
   evidence or the canonical setup.
3. **Run one required control first.** Check setup and verifier logs.
   A nop still runs the verifier. Compare its writes with a similar task
   and check which crates compiled. Multiply measured writes by planned
   attempts, variants and retries. Stop on repeated setup failures or an
   unexplained cache-sized increase. Diagnose before scaling. Keep all
   required validation runs and record failures. Write counts are a
   diagnostic, never part of a model's score.
4. **For new environments or toolkits**, separate setup, indexing, agent
   activity and verification using the phase method above. Check two
   concurrent trials, a clean retry, unchanged seed hashes, failure and
   cancellation cleanup. Do not copy an index per trial or reuse one
   containing another trial's edits. Recheck after runtime upgrades.

On this host, capture the container ID while the control runs using
`podman ps --no-trunc`. After teardown read its main scope in bytes with

```sh
journalctl --user -b "USER_UNIT=libpod-${id}.scope" \
  MESSAGE_ID=ae8f7b866b0347b9af31fe1c80b127c0 -o json |
  jq -r '.IO_METRIC_WRITE_BYTES // empty'
```

Set `id` to the full main container ID. Missing accounting means unknown.
For completed trials use the create-event join above. Compare like
workloads. A read-only task should no longer pay the former 1,377 MiB
hcom cache copy. A verifier compiling hcom still writes hundreds of MiB.
Incremental compilation stays on in verifiers (`fitting-room-5e8`,
2026-12-19). Each of four oracle trials of `compact-late-follow` passed 12/12
checks. The table gives the main container's writes from its journal scope, read
without the `sync -f` flush. Treat the write counts as indicative.

| Variant | Agent builds first | Verifier `CARGO_INCREMENTAL` | MiB written | Verifier |
|---|---|---|---:|---:|
| Reference only | no | default | 582.8 | 63 s |
| Reference only | no | `0` | 54.9 | 55 s |
| Reference, then `cargo test --no-run` | yes | default | 720.2 | 38 s |
| Reference, then `cargo test --no-run` | yes | `0` | 849.8 | 55 s |

Turning incremental compilation off only pays when nothing was built before
verification. When the agent has built, which coding agents usually do, the
changed setting stops the verifier reusing that build. It recompiles the crate:
about 130 MiB more and 17 s slower. Agent builds keep their own settings. Scripts
and logs are in `work/io-5e8/`.
