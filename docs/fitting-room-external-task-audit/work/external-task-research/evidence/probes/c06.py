from types import SimpleNamespace
from execnet.gateway_base import get_execmodel
from xdist.remote import TestQueue, WorkerInteractor
from xdist.scheduler.worksteal import WorkStealingScheduling

class Node:
    shutting_down = False
    def __init__(self,name):
        self.name=name
        self.calls=[]
    def send_steal(self, ids):
        self.calls.append(("steal",list(ids)))
    def send_runtest_some(self, ids):
        self.calls.append(("run",list(ids)))
    def shutdown(self):
        self.shutting_down=True
        self.calls.append(("shutdown",[]))

def controller():
    a,b=Node("A"),Node("B")
    s=WorkStealingScheduling(SimpleNamespace(getvalue=lambda name:["popen","popen"]))
    s.collection=[f"item{i}" for i in range(6)]
    s.node2pending={a:[0,1,2,3],b:[4]}
    s.check_schedule()
    return s,a,b

for local in ([3],[2,3]):
    s,a,b=controller()
    q=TestQueue(get_execmodel("thread"))
    for i in local:
        q.put(i)
    events=[]
    worker=SimpleNamespace(torun=q, sendevent=lambda event,**kw:events.append((event,kw["indices"])))
    _, requested=a.calls[-1]
    print("before reply", local, requested, s.node2pending[a])
    WorkerInteractor.steal(worker,requested)
    with q.lock() as state:
        print("worker",events,list(state))
    s.remove_pending_tests_from_node(a,events[0][1])
    print("after reply",s.node2pending[a],s.node2pending[b],a.calls,b.calls)
s,a,b=controller()
s.mark_test_complete(a,0)
print("crash", s.remove_node(a),s.pending,s.node2pending[b],s.steal_requested_from_node,b.calls)
