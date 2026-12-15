"""Oh My Pi adapter: a thin subclass of Harbor's built-in Pi agent (design D5).

Oh My Pi (``@oh-my-pi/pi-coding-agent``, binary ``omp``) is a Pi fork that keeps Pi's
CLI (``-p --mode json --session-dir --provider --model --thinking``), its config
directory variable (``PI_CODING_AGENT_DIR``) and its session event format, so Harbor's
Pi trajectory and usage parsing is reused unchanged. Differences handled here:

- the store provides the pinned standalone binary;
- the binary is ``omp``, and it needs ``--approval-mode yolo`` to never wait for approval;
- MCP: omp reads ``mcp.json`` from its agent dir natively (Pi needs the
  ``pi-mcp-adapter`` extension, which Harbor installs and loads with ``--extension``).
  Harbor already writes ``mcp.json`` into the isolated ``PI_CODING_AGENT_DIR``; this
  adapter writes it in omp's format and drops the adapter's ``--extension`` flag.
"""

from __future__ import annotations

import json
import shlex
from collections.abc import Iterable
from typing import Any

from harbor.agents.installed.base import ApiUsageLimitError, NonZeroAgentExitCodeError
from harbor.agents.installed.pi import _REMOTE_PI_MCP_ADAPTER_EXTENSION, Pi
from harbor.environments.base import BaseEnvironment, ExecResult

from fitting_room.adapters.pinned import PinnedInstall

ZAI_QUOTA_MESSAGE = "Oh My Pi: Z.AI usage quota exhausted (HTTP 429, code 1308)"


def ended_at_zai_quota(lines: Iterable[str]) -> bool:
    """Identify quota exhaustion on the last completed assistant event."""
    last_message: dict = {}
    for line in lines:
        if '"message_end"' not in line:
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict) or event.get("type") != "message_end":
            continue
        message = event.get("message")
        if isinstance(message, dict) and message.get("role") == "assistant":
            last_message = message
    error = last_message.get("errorMessage")
    # OMP 18.12.6 renders the HTTP status first and the Z.AI error code last.
    return (
        last_message.get("provider") == "zai"
        and last_message.get("stopReason") == "error"
        and isinstance(error, str)
        and error.startswith("429 ")
        and error.rstrip().endswith("(type=1308)")
    )


class OhMyPi(PinnedInstall, Pi):
    store_harness_name = "omp"

    @staticmethod
    def name() -> str:
        return "omp"

    def get_version_command(self) -> str | None:
        return "omp --version"

    def parse_version(self, stdout: str) -> str:
        # `omp --version` prints e.g. "omp/18.12.6"
        return stdout.strip().splitlines()[-1].strip().removeprefix("omp/")

    def _classify_exec_error(self, command: str, result: ExecResult) -> NonZeroAgentExitCodeError:
        if "omp --print --mode json " in command and ended_at_zai_quota(
            (result.stdout or "").splitlines()
        ):
            return ApiUsageLimitError(ZAI_QUOTA_MESSAGE)
        return super()._classify_exec_error(command, result)

    def _build_mcp_config(self) -> dict[str, Any]:
        """omp's native mcp.json: {"mcpServers": {name: {type, command, args | url}}}."""
        servers: dict[str, dict[str, Any]] = {}
        for server in self.mcp_servers:
            if server.transport == "stdio":
                servers[server.name] = {
                    "type": "stdio",
                    "command": server.command,
                    "args": list(server.args),
                }
            else:
                servers[server.name] = {"type": server.transport, "url": server.url}
        return {"mcpServers": servers}

    async def exec_as_agent(self, environment: BaseEnvironment, command: str, **kwargs):
        """Rewrite Pi's run command for omp: Bun instead of nvm, `omp` instead of `pi`,
        and no Pi MCP adapter extension (omp has MCP built in)."""
        command = command.replace(
            f"--extension {shlex.quote(_REMOTE_PI_MCP_ADAPTER_EXTENSION.as_posix())} ", ""
        )
        command = command.replace(". ~/.nvm/nvm.sh; ", "")
        command = command.replace(
            "pi --print --mode json ", "omp --print --mode json --approval-mode yolo "
        )
        return await super().exec_as_agent(environment, command=command, **kwargs)
