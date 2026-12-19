import asyncio
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent / "src"))
from agents import Agent, RunConfig, Runner, RunState, function_tool
from agents.items import ToolCallOutputItem
from agents.testing import ScriptedModel, assistant_message, function_call


async def run():
    review_data = {"workspace_label": "demo-space", "batch": "labels"}
    dispatches = []
    events = []

    @function_tool(needs_approval=True)
    def preview_label(label: str) -> str:
        """Render a local example label."""
        dispatches.append({"tool": "preview_label", "label": label})
        return f"Preview:{label}"

    @function_tool(needs_approval=True)
    def archive_label(label: str) -> str:
        """Record a label in this example run."""
        dispatches.append({"tool": "archive_label", "label": label})
        return f"Archived:{label}"

    def agent():
        start = [
            function_call("preview_label", {"label": "blue"}, call_id="call-preview"),
            function_call("archive_label", {"label": "gray"}, call_id="call-archive"),
        ]
        return Agent(name="label-reviewer", tools=[preview_label, archive_label],
                     model=ScriptedModel([start, [assistant_message("Review complete")]]))

    def pending(result):
        return sorted(
            ({"call_id": item.raw_item.call_id, "tool": item.tool_name,
              "args": json.loads(item.raw_item.arguments)} for item in result.interruptions),
            key=lambda entry: entry["call_id"],
        )

    config = RunConfig(tracing_disabled=True)
    original = agent()
    initial = await Runner.run(original, "Review two labels", context=dict(review_data), run_config=config)
    events.append({"stage": "pending", "requests": pending(initial), "dispatch_count": len(dispatches)})
    by_tool = {item.tool_name: item for item in initial.interruptions}
    state = initial.to_state()
    approve = by_tool["preview_label"]
    reject = by_tool["archive_label"]
    state.approve(approve, always_approve=False)
    events.append({"stage": "decided", "call_id": approve.raw_item.call_id, "decision": "approve",
                   "scope": "one_call", "dispatch_count": len(dispatches)})
    state.reject(reject, always_reject=False, rejection_message="Reviewer declined archive")
    events.append({"stage": "decided", "call_id": reject.raw_item.call_id, "decision": "deny",
                   "scope": "one_call", "dispatch_count": len(dispatches)})
    snapshot = json.loads(json.dumps(state.to_json(), sort_keys=True))
    restored = await RunState.from_json(original, snapshot, strict_context=True)
    statuses = {item.raw_item.call_id: restored._context.get_approval_status(
        item.tool_name, item.raw_item.call_id, existing_pending=item
    ) for item in (approve, reject)}
    events.append({"stage": "restored", "statuses": statuses,
                   "application_context": restored._context.context,
                   "unrelated_preview_status": restored._context.is_tool_approved("preview_label", "new-preview"),
                   "dispatch_count": len(dispatches)})
    finished = await Runner.run(original, restored, run_config=config)
    results = {item.call_id: item.output for item in finished.new_items if isinstance(item, ToolCallOutputItem)}
    model_input = original.model.last_call.input
    assert isinstance(model_input, list)
    model_results = {item["call_id"]: item["output"] for item in model_input
                     if isinstance(item, dict) and item.get("type") == "function_call_output"}
    events.append({"stage": "resumed", "results": results, "model_results": model_results,
                   "dispatches": list(dispatches),
                   "final_output": finished.final_output})

    # These IDs intentionally repeat across independent runs, never within one lineage.
    independent = await Runner.run(agent(), "Review two labels", context=dict(review_data), run_config=config)
    events.append({"stage": "fresh", "requests": pending(independent),
                   "additional_dispatches": len(dispatches) - len(events[-1]["dispatches"])})
    return {"ledger": events}


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run()), indent=2))
