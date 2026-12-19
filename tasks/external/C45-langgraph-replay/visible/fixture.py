import json
from collections import Counter
from operator import add
from pathlib import Path
import sys
from threading import Event, Lock
from typing import Annotated, TypedDict

root = Path(__file__).parent
sys.path[:0] = [str(root / "libs" / part) for part in ("langgraph", "checkpoint", "prebuilt", "sdk-py")]
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver


class State(TypedDict):
    values: Annotated[list[str], add]


class Saver(InMemorySaver):
    def __init__(self):
        super().__init__()
        self.a_committed = Event()

    def put_writes(self, config, writes, task_id, task_path=""):
        super().put_writes(config, writes, task_id, task_path)
        if ("values", ["A"]) in writes:
            self.a_committed.set()


def run_explicitness(replay):
    calls = Counter()
    side_effects = []
    lock = Lock()
    saver = Saver()

    def a(state):
        with lock:
            calls["A"] += 1
            side_effects.append("A: delivered")
        return {"values": ["A"]}

    def b(state):
        with lock:
            calls["B"] += 1
            first = calls["B"] == 1
        if first:
            if not saver.a_committed.wait(10):
                raise RuntimeError("A did not persist in time")
            raise RuntimeError("fixture failure after A persists")
        return {"values": ["B"]}

    builder = StateGraph(State)
    for name, node in (("a", a), ("b", b)):
        builder.add_node(name, node)
        builder.add_edge(START, name)
        builder.add_edge(name, END)
    graph = builder.compile(checkpointer=saver)
    thread = {"configurable": {"thread_id": "delivery-42"}}
    try:
        graph.invoke({"values": []}, thread, durability="sync")
    except RuntimeError as error:
        if str(error) != "fixture failure after A persists":
            raise
    else:
        raise AssertionError("expected B to fail once")

    saved = saver.get_tuple(thread)
    assert saved is not None
    selected = saved.config if replay else thread
    before = dict(calls)
    pending = [value for _, channel, value in saved.pending_writes if channel == "values"]
    final = graph.invoke(None, selected, durability="sync")
    latest = saver.get_tuple(thread)
    assert latest is not None
    saved_id = saved.config["configurable"]["checkpoint_id"]
    supplied_id = selected["configurable"].get("checkpoint_id")
    return {
        "pending_values": pending,
        "calls_before": before,
        "calls_during": {node: calls[node] - before[node] for node in ("A", "B")},
        "result": final["values"],
        "external_effect_count": len(side_effects),
        "same_thread": (latest.config["configurable"]["thread_id"] ==
                        saved.config["configurable"]["thread_id"] == "delivery-42"),
        "explicitly_selected_failed_checkpoint": supplied_id == saved_id,
        "advanced_checkpoint": latest.config["configurable"]["checkpoint_id"] != saved_id,
    }


if __name__ == "__main__":
    print(json.dumps({"resume": run_explicitness(False), "replay": run_explicitness(True)}, indent=2))
