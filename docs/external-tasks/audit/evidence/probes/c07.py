from importlib import metadata
from types import SimpleNamespace
from unittest.mock import patch
from pluggy import PluginManager

class Distribution:
    def __init__(self,*eps): self.entry_points=eps

def entry(name):
    return SimpleNamespace(name=name,group="fixture",load=lambda: (calls.append(name), object())[1])

class Manager(PluginManager):
    def register(self, plugin, name=None):
        if name=="decline":
            return None
        return super().register(plugin,f"canonical:{name}")

calls=[]
for case in ("canonical","declined","blocked"):
    m=Manager("fixture")
    name={"canonical":"alias","declined":"decline","blocked":"blocked"}[case]
    if case=="blocked":
        m.set_blocked(name)
    with patch.object(metadata,"distributions",return_value=[Distribution(entry(name))]):
        count=m.load_setuptools_entrypoints("fixture")
    print(case, "count",count,"load calls",calls,"dist before",len(m.list_plugin_distinfo()))
    if case=="canonical":
        obj=m.get_plugin("canonical:alias")
        print("hook callers",m.get_hookcallers(obj))
        m.unregister(name="canonical:alias")
        print("dist after",len(m.list_plugin_distinfo()))
