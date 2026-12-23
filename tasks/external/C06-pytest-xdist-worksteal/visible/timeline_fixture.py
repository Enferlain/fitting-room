"""Controlled three-branch worksteal fixture using real xdist classes."""

import json
from types import SimpleNamespace

from execnet.gateway_base import get_execmodel
from xdist.remote import TestQueue, WorkerInteractor
from xdist.scheduler.worksteal import WorkStealingScheduling


class FakeNode:
    shutting_down = False

    def __init__(self, name: str) -> None:
        self.name = name
        self.calls: list[tuple[str, list[int]]] = []

    def send_steal(self, ids) -> None:
        self.calls.append(("steal", list(ids)))

    def send_runtest_some(self, ids) -> None:
        self.calls.append(("run", list(ids)))

    def shutdown(self) -> None:
        self.shutting_down = True
        self.calls.append(("shutdown", []))


def make_controller():
    a, b = FakeNode("A"), FakeNode("B")
    sched = WorkStealingScheduling(SimpleNamespace(getvalue=lambda _name: ["popen", "popen"]))
    sched.collection = [f"item{i}" for i in range(6)]
    sched.node2pending = {a: [0, 1, 2, 3], b: [4]}
    sched.check_schedule()
    return sched, a, b


def run_steal_branch(local_queue: list[int]) -> dict:
    sched, a, b = make_controller()
    q = TestQueue(get_execmodel("thread"))
    for idx in local_queue:
        q.put(idx)
    events: list[tuple[str, list[int]]] = []
    worker = SimpleNamespace(
        torun=q,
        sendevent=lambda event, **kw: events.append((event, list(kw["indices"]))),
    )
    _, requested = a.calls[-1]
    WorkerInteractor.steal(worker, requested)
    with q.lock() as state:
        queue_after = list(state)
    sched.remove_pending_tests_from_node(a, events[0][1])
    return {
        "requested": requested,
        "events": events,
        "queue_before": list(local_queue),
        "queue_after": queue_after,
        "pending_a": list(sched.node2pending[a]),
        "pending_b": list(sched.node2pending[b]),
        "steal_requested_from": (
            sched.steal_requested_from_node.name if sched.steal_requested_from_node else None
        ),
        "a_calls": a.calls,
        "b_calls": b.calls,
    }


def run_crash_branch() -> dict:
    sched, a, b = make_controller()
    sched.mark_test_complete(a, 0)
    crash_item = sched.remove_node(a)
    return {
        "crash_item": crash_item,
        "global_pending": list(sched.pending),
        "pending_b": list(sched.node2pending[b]),
        "steal_requested_from": (
            sched.steal_requested_from_node.name if sched.steal_requested_from_node else None
        ),
        "b_calls": b.calls,
    }


if __name__ == "__main__":
    print(
        json.dumps(
            {
                "prefetch_race": run_steal_branch([3]),
                "full_steal": run_steal_branch([2, 3]),
                "donor_crash": run_crash_branch(),
            },
            indent=2,
        )
    )
