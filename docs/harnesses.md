# Harnesses

Per-harness notes. Harbor 0.26.0 ships built-in agents for all five harnesses in scope: `codex`, `claude-code`, `opencode` / `opencode-v2`, `hermes`, and `pi` (base for Oh My Pi). Check options with `uv run harbor agent schema <name>` and credential handling with `uv run harbor agent auth <name>`.

## Adapter wiring in `fr run`

All five harnesses run through fitting-room subclasses that verify the pinned store binary without downloading anything inside a trial:

| Harness | Adapter (`src/fitting_room/adapters/`) | Supported providers | Notes |
|---|---|---|---|
| `codex` | `pinned:FrCodex` | `local` | Responses API only (`/v1/responses`); `CODEX_AUTH_JSON_PATH` / `CODEX_FORCE_AUTH_JSON` are stripped by `fr run` so host login is never uploaded. `disable_web_search = true`. |
| `claude-code` | `pinned:FrClaudeCode` | `zai` | Uses `https://api.z.ai/api/anthropic` with Agent Vault placeholder token (`ANTHROPIC_AUTH_TOKEN`). |
| `opencode` | `pinned:FrOpenCode` | `local` | Uses Harbor's `opencode-v2` agent; OpenAI-compatible Chat Completions. `effort` is recorded in the sidecar, not passed (llama.cpp has no variant flag). |
| `hermes` | `hermes:FrHermes` | `zai`, `local` | Uses native `zai` provider (`GLM_API_KEY` + `GLM_BASE_URL`) for GLM and `openai` provider for local models; exports usage from `state.db`. |
| `omp` | `omp:OhMyPi` | `zai` | Thin subclass of Harbor's `pi` agent; runs `omp -p --mode json --approval-mode yolo` using the pinned standalone binary. |

Local runs with a `serving_profile` check `work/serving/smoke/<profile>--<harness>.json` (written by `fr serve smoke <profile> <harness>`); a failing smoke record skips that run cleanly in `fr run`. Campaigns that combine a local serving profile with GPU tasks enforce distinct `serving_gpu` and `task_gpu` UUIDs (including collisions with `CUDA_VISIBLE_DEVICES` in the profile YAML) and check `[metadata] gpu_vram_gb` via `nvidia-smi`.

## Versions on the host

| Harness | Host version | Notes |
|---|---|---|
| OpenCode | 2.2.6 (nix profile) | npm's `opencode-ai` stable is 1.19.5; the 2.x line is what's installed. Use Harbor's `opencode-v2` agent. |
| Codex | 0.163.0 (`~/.local/bin/codex`) | Local models only (user decision 2026-11-17: no GLM pairing for Codex). Responses API only (`wire_api = "chat"` was removed), so a local backend must serve `/v1/responses`; llama.cpp b12236 does, including streamed function calls. Harbor's built-in `codex` agent is used as is. `fr run` strips `CODEX_AUTH_JSON_PATH` / `CODEX_FORCE_AUTH_JSON` so the host ChatGPT login is never uploaded. |
| Claude Code | 2.1.263 | GLM through `https://api.z.ai/api/anthropic` with a placeholder token (Agent Vault substitutes the real key). |
| Hermes | v0.0.0 (2026.9.24), upstream `27e38935` (nix); benchmark pin `f97608f1` (`v2026.9.24`) | Adapter `fitting_room.adapters.hermes:FrHermes`, a thin subclass of Harbor's `hermes` agent; see docs/spikes.md 4.1 for what it changes. |
| Oh My Pi | 18.12.6 (nix profile; npm `@oh-my-pi/pi-coding-agent`) | Adapter `fitting_room.adapters.omp:OhMyPi`, a thin subclass of Harbor's `pi` agent: uses the pinned standalone binary from the store, runs `omp -p --mode json --approval-mode yolo`. Harbor's Pi trajectory/usage parsing works unchanged. Built-in `zai` provider reads `ZAI_API_KEY`. Day-to-day default `zai/glm-5.3:max`. |

## Historical local-model smoke results

Serving profile `qwen35-9b-3080` (`uv run fr serve up qwen35-9b-3080`), task `spikes/hello`:

| Harness | Command | Protocol | Result |
|---|---|---|---|
| OpenCode 2.2.6 | `harbor run -p spikes/hello -a opencode-v2 -m openai/qwen3.5-9b --ak version=2.2.6 --ak base_url=http://host.docker.internal:18080/v1 --ae OPENAI_API_KEY=placeholder` | OpenAI-compatible via llama-server | reward 1, no exception, usage recorded (12,042 in / 6,030 cached / 65 out), ATIF `agent/trajectory.json` written (2026-11-17) |
| Codex 0.163.0 | `fr run smoke-codex` (`codex-qwen35-9b`) | Responses API via llama-server | reward 1, ATIF with an `exec_command` tool call, usage recorded (12,691 in / 6,336 cached / 63 out), install 2.5 min (2026-11-18) |
| Hermes 2026.9.24 (`f97608f1`) | `fr run smoke-hermes` (`hermes-qwen35-9b`) | OpenAI-compatible via llama-server | reward 1, ATIF written, usage from the session export (10,644 in / 10,513 cached / 68 out) (2026-11-17) |

### Live isolation, arm mapping, and toolkit checks (2026-12-20)

Verified in rootless Podman against live `strata/qwen4` (`:8080`, local harnesses) and `zai/glm-5.3-flash` (`claude-code`, `omp`):

- **Empty harness home (`4.2`):** `codex` 0.163.0 (17s), `opencode` 2.2.6 (12s), and `claude-code` 2.1.263 (7s) passed `home-check` (`reward=1.0`, zero host `auth.json` / `AGENTS.md` / `CLAUDE.md` leaks).
- **Arm mapping (`4.5`):** All five adapters passed with `system_append.md` (`codex` via prepended `developer_instructions` in `$CODEX_HOME/config.toml`, `opencode` via `opencode.json#instructions`, `claude-code` and `omp` via `--append-system-prompt`, `hermes` via `$HERMES_HOME/SOUL.md`). Caught and fixed a `codex` bug where `grep -v` exited 1 on empty `config.toml` and `developer_instructions` must sit before any `[table]` header.
- **Opt-in MCP + skill + `announce_text` (`4.6a`):** All five adapters passed `toolkit-fixture` (`reward=1.0`: `PONG_MCP_46A`, `SKILL_PHRASE_46A`, `ANNOUNCE_46A`) using a self-contained `node -e` stdio MCP server (`fr-base/cpu:1` has `/usr/local/bin/node`, no `python3`) and `fitting_room.json` recorded exact `placement` and `announce_applied: true`.
- **Broken-profile smoke gate (`5.3`):** Standalone `llama-swap.exe` on `127.0.0.1:18080` with `broken-smoke-53` failed `opencode` smoke (`NonZeroAgentExitCodeError`), subsequent `run_campaign()` returned 0 jobs with skip reason, and `serve_down()` closed port 18080 cleanly.
- **Local protocols (`5.4`):** OpenCode and Hermes use OpenAI-compatible Chat Completions; Codex uses Responses API (`/v1/responses`); Claude Code is `zai`-only (Anthropic Messages endpoint via Agent Vault) per `runner.py:SUPPORTED`.

llama.cpp ignores the API key; the local placeholder is `no-key-required` because Hermes rejects obvious placeholders.

## Agent Vault and historical GLM smoke results

Benchmarks use GLM 5.3 / GLM 5.3 Flash and local models only (no GPT or Claude models). Sandboxes never hold a real key: Agent Vault on the host intercepts `api.z.ai` (containers resolve it to its FakeIP range through Podman) and substitutes the key in-flight. The container only needs Agent Vault's **public** root CA, mounted by a run-level overlay that sets `NODE_EXTRA_CA_CERTS`, `SSL_CERT_FILE`, `REQUESTS_CA_BUNDLE` and `CURL_CA_BUNDLE`. Without it, TLS verification fails (`verify=20`).

| Harness | Command | Result |
|---|---|---|
| Oh My Pi 18.12.6 | `fr run smoke-omp` (`omp-glm53flash-medium`) | reward 1, no exception; ATIF trajectory with tool calls; omp reports z.ai-priced cost ($0.0013). For Flash it chose z.ai's OpenAI-compatible API (2026-11-17) |
| Hermes 2026.9.24 (`f97608f1`) | `fr run smoke-hermes-glm` (`hermes-glm53flash-medium`) | reward 1; native `zai` provider on the coding endpoint; usage 10,141 in / 10,048 cached / 51 out. Hermes sends `thinking: enabled` plus `reasoning_effort` for GLM 5.3; Flash at medium returned 0 reasoning tokens on this trivial task, and the same request sent directly does too, so that is the model's adaptive thinking, not the harness (2026-11-18) |
| Claude Code 2.1.263 | `ANTHROPIC_AUTH_TOKEN=av-managed-key harbor run -p spikes/hello -a claude-code -m anthropic/glm-5.3-flash --ak version=2.1.263 --ak max_turns=10 --base-url https://api.z.ai/api/anthropic --api-key-name ANTHROPIC_AUTH_TOKEN --extra-docker-compose work/overlays/agent-vault-ca.compose.yaml` | reward 1, no exception (2026-11-17) |

**Cost caveat:** Claude Code reported `cost_usd: 0.171` for this run, which is its estimate at Anthropic prices, not GLM's. Scoring must compute GLM cost from `configs/prices.toml` and ignore harness-reported cost for non-native providers.

### Comparing GLM reasoning effort

`effort` requests a harness setting. Its wire representation depends on the
harness, model, and endpoint. For example, with GLM 5.3 Flash, Oh My Pi 18.12.6
maps `medium` to `low` on the coding endpoint, Hermes sends `medium` to that
endpoint, and Claude Code 2.1.263 sends adaptive thinking with
`output_config.effort = "medium"` to the Messages endpoint. Keep the harness,
model, and route visible when comparing results. See the
[wire capture](spikes.md#glm-effort-wire-capture-2026-11-21) for details.

## Through `fr run`

`configs/campaigns/smoke-real.toml` (hello task, 1 repeat) passed for both supported pairs on 2026-11-17: `cc-glm53flash-medium` (Claude Code 2.1.263 + GLM 5.3 Flash) and `oc-qwen35-9b` (OpenCode 2.2.6 + local Qwen3.5-9B).

## Podman harnesses and toolkits

`fr run` provisions each selected harness version before starting Harbor and
mounts its installation read-only into every trial. To provision a version in
advance, run `fr harness ensure <name> <version>`. Use the full source SHA as
Hermes's version. The defaults live in `configs/runs/`.

`dev-stack` (`configs/toolkits/dev-stack/`) adds bd and OpenSpec to PATH. Its
`[store]` pins select the tools to provision and identify the shared install.
Each trial initializes bd from
the copied snapshot's JSONL export. Select it with `toolkit = "dev-stack"` in a
run config. Other toolkits can still register MCP servers and skills through
Harbor. The `hook` item kind has no harness support yet.

See [Podman section 5 results](spikes.md#podman-section-5-harness-and-toolkit-stores-2026-11-20)
for the current smoke and its snapshot preparation.

`fr run smoke-toolkit-qwen4` exercised the current `dev-stack` in Podman on
2026-12-11. Both Codex 0.163.0 (Responses over HTTP after WebSocket fallback)
and OpenCode 2.2.6 (Chat Completions) used bd and OpenSpec and scored 1 with
zero trial exceptions. Agent execution took 18.7 s and 12.2 s, respectively.
Both used `strata/qwen4` through the existing llama-swap endpoint on port
8080. Local artifacts are in `results/smoke-toolkit-qwen4/20261211-112647/`.
MCP remains available to explicitly configured toolkits.

### Historical Docker toolkit spike (task 4.6)

Smoke task `spikes/toolkit-check` (hermes-agora snapshot), 2026-11-19:

| Harness + model | Server registered | MCP tool called | Reward |
|---|---|---|---|
| Claude Code + GLM 5.3 Flash | yes | yes | 1 |
| omp + GLM 5.3 Flash | yes (omp-native `mcp.json`) | yes | 1 |
| Hermes + GLM 5.3 Flash | yes | yes | 1 |
| Hermes + Qwen3.5-9B | yes | yes | 1 |
| OpenCode + Qwen3.5-9B | yes (`mcp connected ... tools=17`) | no, used shell | 0 |
| Codex + Qwen3.5-9B | yes (`codex mcp list`: enabled) | no, only `list_mcp_resources` | 0 |
| Claude Code + GLM, toolkit `none` | (none) | (none); bd/openspec absent | 0 |

How an MCP call appears in each trajectory (for the toolkit-usage score, task 8.1):

- Claude Code: function `mcp__codebase-memory__<tool>`.
- omp: function `write` with `path` `xd://mcp__codebase_memory_<tool>` (omp's tool-call
  convention); the content is the JSON arguments.
- Hermes: `tool_search` / `tool_describe`, then `tool_call` with
  `calls[].name = mcp__codebase_memory__<tool>`.
- Codex: `mcp_tool_call` items in `codex.txt` with `server` and `tool`;
  `list_mcp_resources` is a resource probe, not a tool call.
- OpenCode: MCP tools are registered as `<server>_<tool>`.

With web access, a `none` run tried `npx -y openspec`: "toolkit off" means not provided,
not unobtainable.
