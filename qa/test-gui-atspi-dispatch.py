#!/usr/bin/env python3
"""Regression for GI Accessible/Text name collision and unique action selection.
Exercise exact functions extracted from the driver; never initialize accessibility
or invoke any actual installer control on the host.
"""
import ast,pathlib,types,re
path=pathlib.Path(__file__).with_name("drive-installer-webui.py")
tree=ast.parse(path.read_text())
names={"norm","snapshot","activate","control","enabled_control","heading","page_text","target_visible","method_page","storage_page","review_page","has"}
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
button=Node("button","Next",("click",))
env={"Atspi":types.SimpleNamespace(Text=Text,Action=Action,StateType=types.SimpleNamespace(SHOWING=1,ENABLED=2,SENSITIVE=3),get_desktop=lambda _:doc),
     "GLib":types.SimpleNamespace(Error=RuntimeError),"re":re,
     "walk":lambda root:iter([doc,text,button]),"state":lambda *args:True}
exec(compile(ast.Module(body=funcs,type_ignores=[]),str(path),"exec"),env)
items=env["snapshot"]()
assert [(role,name) for _,role,name in items]==[("document web","fedora installation"),("paragraph","example text"),("button","next")]
env["activate"](env["control"](items,"next"),"next")
assert button.clicked==[0]
for actions in ((),("click","press"),("unknown",)):
    other=Node("push button","Test",actions)
    try:env["activate"](other,"test")
    except AssertionError:pass
    else:raise AssertionError("Unsafe ambiguous action accepted")
    assert not other.clicked
legacy=Node("push button","Next",("click",))
assert env["control"]([(legacy,"push button","next")],"next") is legacy
assert not env["enabled_control"](items+[(legacy,"push button","next")],"next")
env["state"]=lambda node,which:which!=2
assert not env["enabled_control"](items,"next")
env["state"]=lambda *args:True
def fake(*pairs):
    return [(Node(role,name),role,name) for role,name in pairs]
method=fake(("heading","destination"),("heading","how would you like to install?"),("text","virtio disk (vda)"))
assert env["method_page"](method)
assert not env["method_page"](method+fake(("text","usb (sda)")))
assert not env["method_page"](fake(("list item","2installation method"),("text","vda")))
storage=fake(("heading","encryption"),("check box","encrypt my data"))
assert env["storage_page"](storage)
review=fake(("list item","4review and install"),("button","erase data and install"),("text","installation type"),("text","storage"),("text","vda"))
assert env["review_page"](review)
assert not env["review_page"](review+fake(("heading","configuration is incomplete")))
assert not env["review_page"](review+fake(("text","sda1")))
print("QA_GUI_ATSPI_DISPATCH=pass (15 scenarios)")
