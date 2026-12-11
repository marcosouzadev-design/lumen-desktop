#!/usr/bin/env python3
"""Regression for GI Accessible/Text name collision and unique action selection.
Exercise exact functions extracted from the driver; never initialize accessibility
or invoke any actual installer control on the host.
"""
import ast,pathlib,types
path=pathlib.Path(__file__).with_name("drive-installer-webui.py")
tree=ast.parse(path.read_text())
names={"norm","snapshot","activate"}
funcs=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
assert len(funcs)==len(names)
class Node:
    def __init__(self,role,name="",actions=()):
        self.role,self.name,self.actions=role,name,list(actions)
        self.clicked=[]
    def get_role_name(self):return self.role
    def get_name(self):return self.name
    def get_text_iface(self):return self
    def get_text(self):return self
    def get_action_iface(self):return self
class Text:
    @staticmethod
    def get_character_count(obj):return 800
    @staticmethod
    def get_text(obj,start,end):
        assert (start,end)==(0,500)
        return " Example Text "
class Action:
    @staticmethod
    def get_n_actions(obj):return len(obj.actions)
    @staticmethod
    def get_action_name(obj,i):return obj.actions[i]
    @staticmethod
    def do_action(obj,i):
        obj.clicked.append(i);return True
doc=Node("document web","Fedora Installation")
text=Node("paragraph")
button=Node("push button","Next",("click",))
env={"Atspi":types.SimpleNamespace(Text=Text,Action=Action,StateType=types.SimpleNamespace(SHOWING=1),get_desktop=lambda _:doc),
     "GLib":types.SimpleNamespace(Error=RuntimeError),
     "walk":lambda root:iter([doc,text,button]),"state":lambda *args:True}
exec(compile(ast.Module(body=funcs,type_ignores=[]),str(path),"exec"),env)
items=env["snapshot"]()
assert [(role,name) for _,role,name in items]==[("document web","fedora installation"),("paragraph","example text"),("push button","next")]
env["activate"](button,"next")
assert button.clicked==[0]
for actions in ((),("click","press"),("unknown",)):
    other=Node("push button","Test",actions)
    try:env["activate"](other,"test")
    except AssertionError:pass
    else:raise AssertionError("Unsafe ambiguous action accepted")
    assert not other.clicked
print("QA_GUI_ATSPI_DISPATCH=pass (5 scenarios)")
