from typing import Annotated,TypedDict
from operator import add
from threading import Event
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

class State(TypedDict):
    values: Annotated[list[str],add]

class Saver(InMemorySaver):
    def __init__(self):
        super().__init__()
        self.sibling_saved=Event()
    def put_writes(self, config, writes, task_id, task_path=""):
        super().put_writes(config,writes,task_id,task_path)
        if ("values",["A"]) in writes:
            self.sibling_saved.set()

def scenario(replay):
    calls=[]
    saver=Saver()
    def a(s):
        calls.append("A")
        return {"values":["A"]}
    def b(s):
        calls.append("B")
        if calls.count("B")==1:
            assert saver.sibling_saved.wait(5)
            raise RuntimeError("fixture failure")
        return {"values":["B"]}
    builder=StateGraph(State)
    for name,node in (("a",a),("b",b)):
        builder.add_node(name,node)
        builder.add_edge(START,name)
        builder.add_edge(name,END)
    graph=builder.compile(checkpointer=saver)
    config={"configurable":{"thread_id":"trial"}}
    try:
        graph.invoke({"values":[]},config,durability="sync")
    except RuntimeError as e:
        assert str(e)=="fixture failure"
    saved=saver.get_tuple(config)
    print("pending",[(name,val) for _,name,val in saved.pending_writes if name=="values"])
    use=saved.config if replay else config
    result=graph.invoke(None,use,durability="sync")
    print("explicit checkpoint" if replay else "latest resume",result,sorted(calls))
for replay in (False,True):
    scenario(replay)
