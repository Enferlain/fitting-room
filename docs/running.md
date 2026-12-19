# Running benchmarks

A **campaign** runs a set of tasks under one or more **run configurations**, several times each, through [Harbor](https://docs.harborframework.com) in rootless Podman on WSL. Results stay local under `results/` (gitignored).

```sh
uv run fr run <campaign>
```

`fr run` validates the campaign and every run configuration it names before anything starts, and lists every problem it finds at once. It then runs one Harbor job per configuration and prints a pass / fail / infrastructure-error count for each.

## Try it: free smoke campaign

This uses Harbor's built-in test agents (`oracle` applies the reference solution, `nop` does nothing), so it costs nothing and needs no API keys:

```sh
uv run fr run smoke-hello
```

Expected output (paths differ):

```text
test-oracle: 3 passed, 0 failed, 0 infrastructure errors (pass rate 100%) -> results/smoke-hello/<stamp>/test-oracle
test-nop: 0 passed, 3 failed, 0 infrastructure errors (pass rate 0%) -> results/smoke-hello/<stamp>/test-nop
```

## Run configuration: `configs/runs/<name>.toml`

One harness × model × arm × toolkit (× serving profile) combination. The file name is the configuration's name.

```toml
harness = "claude-code"              # codex | claude-code | opencode | hermes | omp
harness_version = "2.1.263"    # required: the exact version installed in the sandbox
model = "zai/glm-5.3"          # required: '<provider>/<model id>' (zai or local)
effort = "medium"              # required: reasoning effort, passed explicitly
arm = "stock"                  # optional, default "stock": configs/arms/<arm>/
toolkit = "none"               # optional, default "none": configs/toolkits/<toolkit>/
# serving_profile = "qwen-coder-3090"  # required for local models: configs/serving/<name>.yaml
```

Rejected before any trial starts:

- missing `harness_version`, `model` or `effort` (for real harnesses);
- a `local/...` model without exactly one of `serving_profile` and `local_port`,
  or either setting on a hosted model;
- an `arm`, `toolkit` or `serving_profile` with no matching directory or file;
- an unknown harness or an unknown field (typos are errors, not ignored);
- a harness whose adapter is not implemented yet.

`harness = "oracle"` and `harness = "nop"` are test-only and need nothing else (see `configs/runs/test-*.toml`).

## Models and providers

The provider is the part of `model` before the slash. Benchmarked models are GLM and local models (GPT and Claude models are not benchmarked).

| Provider | Example `model` | How it connects |
|---|---|---|
| `zai` | `zai/glm-5.3`, `zai/glm-5.3-flash` | The harness uses Z.AI's Messages or OpenAI-compatible coding endpoint. Agent Vault substitutes the real key for `av-managed-key` in flight. `fr run` mounts Agent Vault's public CA into the sandbox. Agent Vault must be unlocked. |
| `local` | `local/strata/qwen4` | A host-loopback endpoint reached through `host.containers.internal` with a placeholder key. Set `local_port` to attach to an existing server, or set `serving_profile` and start it with `uv run fr serve up <profile>` on port 18080. |

`smoke-toolkit-qwen4` runs Codex and OpenCode on the bd and OpenSpec
smoke task. It expects an existing server on port 8080 advertising
`strata/qwen4` and supporting Responses and Chat Completions.

Only harness × provider pairs that have passed a smoke run are accepted (see `docs/harnesses.md`); others are refused before anything starts. Currently, Claude Code and Oh My Pi use z.ai, Codex and OpenCode use the local endpoint, and Hermes supports both.

```sh
uv run fr serve up qwen35-9b-3080   # only needed for local models
uv run fr run smoke-real            # one hello trial per supported pair
uv run fr serve down qwen35-9b-3080
```

## Campaign: `configs/campaigns/<name>.toml`

```toml
runs = ["codex-medium", "claude-code-medium"]   # run configuration names
repeats = 3                                     # trials per task per configuration (default 3)
n_concurrent_trials = 1                        # serialize trials (default 4; GLM runs are capped at 2)
agent_timeout_multiplier = 2.0                  # optional: double the task's agent budget

[tasks]
include = ["tasks/sd-scripts/*", "tasks/hcom/*"]  # globs, relative to the repo root
exclude = ["tasks/hcom/flaky-*"]                  # optional globs to drop
repos = ["sd-scripts"]                            # optional: task.toml [metadata] repo
tracks = ["coding"]                               # optional: coding | investigative

[gpu]                                             # optional; see local model serving
serving_gpu = "GPU-4cec666b-991c-fe31-e63f-6455bc828119"   # RTX 3090
task_gpu    = "GPU-510ddc27-95ac-c62f-d49b-242cc5183c72"   # RTX 3080
```

A directory counts as a task when it contains `task.toml`. A campaign whose selection matches no tasks is rejected.

The optional `agent_timeout_multiplier` scales each task's `[agent] timeout_sec`.
For a smoke task with a 600-second timeout, `2.0` allows 20 minutes for agent
execution. The multiplier is saved in the generated `job-config.json`. Setup
and verifier timeouts use their existing settings.

## Agent internet access

Use `network_mode = "public"` for standalone web research tasks whose answer
can legitimately come from the public web. To exercise public HTTPS from a
Podman trial, run `uv run fr run smoke-web-research`. The campaign uses the
oracle, a no-op control, and Claude Code with GLM 5.3 Flash through Agent Vault.

For coding tasks sourced from a repo with a public upstream, set
`network_mode = "allowlist"` in `[agent]`. Limit additional hosts to the package
registries the task needs. `fr run` adds the selected model endpoint. The
verifier's network settings are configured separately.

Select `toolkit = "dev-stack"` in a run configuration to provide Beads and
OpenSpec. Beads loads issue data from the repo snapshot's JSONL into a trial-local
database. A connection to the source repo's Dolt server is unnecessary.

## Results layout

```text
results/<campaign>/<YYYYmmdd-HHMMSS>/
  <run name>/                 # one Harbor job per run configuration
    job-config.json           # the exact Harbor JobConfig used
    result.json, job.log      # Harbor job summary
    <task>__<id>/             # one directory per trial
      result.json             # Harbor: rewards, timings, agent usage, exception_info
      fitting_room.json       # resolved run config, arm/toolkit/serving digests, task version
      agent/ verifier/ trial.log
```

## Outcomes

Each trial is **pass**, **fail** or **infrastructure error**:

- An exception that leaves no valid reward (sandbox start, endpoint unreachable, auth, rate limit and similar) is an infrastructure error. It is excluded from pass rate and counted separately.
- For OMP Z.AI quota exits (HTTP 429, code 1308), campaign summaries use
  the terminal provider error in the native agent log. This also applies
  when reading an older trial that recorded a generic process or network error.
- For agent timeouts, context-window overflows and non-zero agent exits, the
  verifier can still grade the final state. The campaign summary separately
  counts agent timeouts. A trial whose verifier awards full credit can
  contribute to both the pass count and the timeout count.
- Exception types Harbor does not recognise are treated as infrastructure errors, so an adapter bug is never scored as a model failure.
- A trial with no reward at all is an infrastructure error.

## Podman setup (one time)

Enable rootless Podman in the WSL distro. On NixOS, enable
`virtualisation.podman.enable` with `dockerCompat = false`. Configure pasta
for loopback access in `~/.config/containers/containers.conf` if the trials
need to reach a model or probe on the host:

```toml
[network]
pasta_options = ["--map-host-loopback", "169.254.1.2"]
```

```sh
podman build -t localhost/fr-base/cpu:1 images/base-cpu
fr_store=${FR_STORE:-$HOME/.local/share/fitting-room/store}
mkdir -p "$fr_store/tools"
nix build nixpkgs#docker-compose -o "$fr_store/tools/docker-compose"
uv run fr doctor
```

`fr run` uses Compose V2 over the Podman socket with Windows executables removed from its
PATH. Set `FR_PODMAN_COMPOSE_PROVIDER` to select another Linux Compose V2 binary.
Set `FR_STORE` to override `~/.local/share/fitting-room/store`. Keep the store, uv cache,
Podman graph root, tasks and results on the WSL filesystem. The uv cache and store must
share a filesystem for hardlinks.

Each repo uses the canonical environment in `configs/repos/<repo>.toml`. `fr run`
provisions missing environments and pinned harnesses before starting Harbor. To
prepare or inspect these inputs separately:

```sh
uv run fr env ensure <repo>
uv run fr env check tasks/<repo>/<slug>
uv run fr harness ensure <name> <version>
uv run fr store gc
```

`fr env check` compares the task's historical locks against the canonical commit.
It reports package version changes in `uv.lock` and in `Cargo.lock` beside each
warmed Rust manifest. `fr store gc` previews unused
environments, harnesses and toolkits. Add `--apply` to remove the listed entries.

## Materializing a task's repo snapshot

Declare the shared image in `task.toml`:

```toml
[environment]
docker_image = "fr-base/cpu:1"
```

```sh
uv run fr task materialize tasks/<repo>/<slug>
```

The command uses `[metadata] repo` and `start_commit` to archive the local source
commit from `~/Projects/<repo>` (override the parent with `FR_REPOS_DIR`). It strips
credential files, outward symlinks and Beads connection state, then creates one fresh
Git commit without remotes, hooks or reflogs. The snapshot is gitignored and the
materialization record stays in `environment/.materialized.json`. Submodules are
reported and their contents are omitted. Each trial copies the snapshot into
`/work/<repo>` and mounts the canonical dependencies read-only.

Per-repo excludes live in `configs/repos/<repo>.toml` (`exclude` = glob patterns on
repo-relative paths). pytortch-backend-experiments drops its generated stage artifacts
(17,789 of 21,448 files at `0ad1b254`), which flood git, ripgrep and codebase-memory. A
task that needs some of them lists them under `[metadata] snapshot_include`; both are
recorded in `environment/.materialized.json`.

For pytortch-backend-experiments, trials always prepare the isolated Stage 0
Python environment and offline Cargo tools. Snapshots that contain
`cubecl_torch` also receive its two warmed target directories and run its native
build. Earlier snapshots skip that build and use the same canonical tools.

### Environment variants

A repo has one canonical environment (`[benchmark]`). When newer snapshots need
crates or a toolchain the canonical seed lacks, add a variant to the same file
instead of moving the canonical commit:

```toml
[benchmark.variants.dec2026]
commit = "<full commit>"   # warmed at this commit
rust = "1.99.0"            # any [benchmark] key may be overridden
```

Provision it with `uv run fr env ensure <repo>@dec2026`. A task opts in with
`[metadata] benchmark_env = "dec2026"`; tasks without it keep the canonical
environment, so existing tasks and their scores are unaffected. Variants are
stored under their own keys next to the canonical seed and `fr store gc`
keeps them. hcom and pytortch-backend-experiments have `dec2026` variants for
December 2026 snapshots. Check a candidate's locks offline before authoring
against a variant, with `RUSTUP_AUTO_INSTALL=0` and `RUSTUP_TOOLCHAIN` set so
rustup cannot install into the seed.

A seed keeps vendored path dependencies warm (pytortch's `sources/cubecl` and
`sources/cubek`). Cargo judges path dependencies by mtime, not content. A file
older than the build counts as fresh. A package whose build script declares no
inputs is fingerprinted by its newest file's mtime, compared for equality. Seed
files carry the seed commit's time, and snapshot files their own commit's.
pytortch trial setup therefore does three things:

- It gives every vendored file the seed commit's time, so crates that match the
  seed stay warm even when the snapshot is a different commit.
- It touches vendored files whose content differs from the seed commit, so Cargo
  rebuilds those crates. Afterwards it sets them to the seed time as well. The
  list travels inside the setup command, and the tree ends uniform, so the agent
  cannot see which files change later in history.
- The bridge workspace keeps the seed commit's build of the native crate,
  because warming cleans only each workspace's own members. Setup touches all of
  that crate's files before `build.sh`, so Cargo rebuilds it in seconds, and then
  restores their snapshot mtimes.

Rebuilding differing vendored crates costs minutes per trial. Prefer a variant
whose `sources/` tree matches the task's snapshot exactly. Compare
`git rev-parse <commit>:sources` for the variant commit and the snapshot's `HEAD`.
pytortch has `dec10`, `dec12`, `dec15`, `dec16fp8` and `dec17` variants for this.

## Before repeating trials

Follow [the write checks](trial-writes.md#before-scaling-a-task-or-benchmark)
when introducing tasks, toolkits or environments. Run a single control
before scaling up. Native Cargo and target caches use private overlay
volumes over the canonical seed. The Linux store and results paths must
support overlay mounts and use simple path names without spaces or mount
option separators. Setup fails if those mounts cannot be verified.
Check [cleanup instructions](trial-writes.md#what-changed) after a hard kill.

## Checking task quality

```sh
uv run fr task check tasks/<repo>/<slug> [--run cc-glm53flash-high-authoring] [--rubric rubric.toml]
```

Use this instead of `harbor check`, which runs its reviewer with its own environment
and agent settings. `fr task check` assembles the reviewer task with Harbor's code and
uses Harbor's default rubric unless `--rubric` is given. It runs the reviewer as a
one-trial campaign on the shared Podman base with the selected run configuration.
`environment/repo/` is left out of the reviewed copy. The reviewer's instruction
describes the snapshot setup instead. The reviewer gets only the model endpoint. The
wrapper task stays in `work/task-checks/<task>/<stamp>/`, and the per-criterion result
is written to `results/task-check/<stamp>/<run>/check_report.json`.

## Sequential acceptance campaign

`podman-acceptance` runs three oracle repeats per available task and spike. It
uses the dev-stack toolkit for the toolkit smoke, and pins the task GPU to the
local RTX 3080. Update its UUID for a different host. Materialize each repo-backed
task first, including `spikes/toolkit-check` and `spikes/sd-rust-check`. For a
zero-build measurement, start with the shared base and the Harbor egress sidecar
already present. Harbor prepares the sidecar when it first runs an allowlisted trial.

The two host-service spikes need a fixture on the same loopback port used by the
benchmark model endpoint. With that port free, serve a file named `ping` containing
`fitting-room-pong` from a temporary directory using
`python3 -m http.server 18080 --bind 127.0.0.1 --directory <fixture-dir>`. Then run
`uv run fr run podman-acceptance` and stop the fixture server after the campaign.
