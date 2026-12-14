#!/usr/bin/env python3
"""Regression for GI Accessible/Text name collision and unique action selection.
Exercise exact functions extracted from the driver; never initialize accessibility
or invoke any actual installer control on the host.
"""
import ast,pathlib,types,re,json,tempfile
from gui_click_protocol import click_point,input_target
path=pathlib.Path(__file__).with_name("drive-installer-webui.py")
tree=ast.parse(path.read_text())
names={"norm","labels","matches_label","welcome_page","snapshot","activate","focused_control","focus_for_input","control","enabled_control","heading","page_text","target_visible","method_page","storage_page","review_page","has"}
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
    def get_component_iface(self):return self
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
button=Node("button","Next",())
class Component:
    @staticmethod
    def get_extents(node,kind):return types.SimpleNamespace(x=100,y=200,width=80,height=30)
env={"Atspi":types.SimpleNamespace(Text=Text,Action=Action,Component=Component,CoordType=types.SimpleNamespace(SCREEN=0),StateType=types.SimpleNamespace(SHOWING=1,ENABLED=2,SENSITIVE=3,FOCUSED=4),get_desktop=lambda _:doc),
     "GLib":types.SimpleNamespace(Error=RuntimeError),"re":re,
     "walk":lambda root:iter([doc,text,button]),"state":lambda *args:True}
exec(compile(ast.Module(body=funcs,type_ignores=[]),str(path),"exec"),env)
items=env["snapshot"]()
assert [(role,name) for _,role,name in items]==[("document web","fedora installation"),("paragraph","example text"),("button","next")]
with tempfile.TemporaryDirectory() as td:
    env.update({"click_sequence":0,"time":types.SimpleNamespace(time=lambda:1000),
                "json":json,"pathlib":pathlib,"__file__":str(pathlib.Path(td)/"FULL.PY"),
                "subprocess":types.SimpleNamespace(run=lambda *a,**k:None)})
    env["activate"](env["control"](items,"next"),"next")
    req=json.loads((pathlib.Path(td)/"Q000001.TXT").read_text())
    assert req["label"]=="next" and req["role"]=="button" and req["bounds"]==[100,200,80,30]
    assert click_point(req,1,1001,(1280,800),"GUI_FULL_PAGE=welcome",0)==(140,215)
    for bad,seq,now,dims,report,count in (
        (dict(req,bounds=[1270,0,20,20]),1,1001,(1280,800),"GUI_FULL_PAGE=welcome",0),
        (req,2,1001,(1280,800),"GUI_FULL_PAGE=welcome",0),
        (req,1,1100,(1280,800),"GUI_FULL_PAGE=welcome",0),
        (req,1,1001,(1024,768),"GUI_FULL_PAGE=welcome",0),
        (req,1,1001,(1280,800),"",0),
        (dict(req,label="erase data and install"),1,1001,(1280,800),"GUI_FULL_PAGE=welcome",0),
        (dict(req,label="quit"),1,1001,(1280,800),"GUI_FULL_PAGE=welcome",0),
    ):
        try:click_point(bad,seq,now,dims,report,count)
        except AssertionError:pass
        else:raise AssertionError("Invalid click accepted")
    assert not button.clicked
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
print("QA_GUI_ATSPI_DISPATCH=pass (accessibility and QMP request guards)")

# RC7 real PT-BR welcome labels and upstream translation aliases.
ptnext=Node("button","Próximo")
ptwelcome=fake(("heading","bem-vindo. vamos instalar o lumen desktop agora."),
               ("menu item","português (brasil)"),("paragraph","br"))
assert env["welcome_page"](ptwelcome)
assert not env["welcome_page"](ptwelcome[:-1])
assert env["control"]([(ptnext,"button","próximo")],"next") is ptnext
assert not env["enabled_control"]([(ptnext,"button","próximo"),(button,"button","next")],"next")
assert not env["enabled_control"](fake(("button","próximo passo")),"next")
with tempfile.TemporaryDirectory() as td:
    env.update({"click_sequence":0,"__file__":str(pathlib.Path(td)/"FULL.PY")})
    env["activate"](ptnext,"next")
    req=json.loads((pathlib.Path(td)/"Q000001.TXT").read_text())
    assert req["label"]=="next"
    assert click_point(req,1,1001,(1280,800),"GUI_FULL_PAGE=welcome",0)==(140,215)
ptmethod=fake(("heading","destinação"),("heading","como você gostaria de instalar?"),
              ("text","virtio disk (vda)"),("radio button","usar todo o disco"))
assert env["method_page"](ptmethod)
assert not env["method_page"](ptmethod+fake(("text","sda")))
assert env["matches_label"]("usar todo o disco","use entire disk")
assert env["storage_page"](fake(("heading","criptografia"),("check box","criptografar meus dados")))
ptreview=fake(("list item","4revisar e instalar"),("button","apagar dados e instalar"),
              ("text","tipo de instalação"),("text","armazenamento"),("text","vda"))
assert env["review_page"](ptreview)
assert not env["review_page"](ptreview+fake(("heading","a configuração está incompleta")))
assert not env["review_page"](ptreview+fake(("text","nvme0n1")))
assert not env["enabled_control"](fake(("button","apagar dados e instalar?")),"erase data and install")
assert env["matches_label"]("compreendo que todos os dados existentes serão apagados dos discos selecionados","i understand that all existing data will be erased from the selected disks")
assert env["heading"](fake(("heading","instalado com sucesso")),"successfully installed")
print("QA_GUI_PTBR_DISPATCH=pass")

# Invalid screen coordinates must not create an unguarded click.
class NoScreenComponent:
    @staticmethod
    def get_extents(node,kind):return types.SimpleNamespace(x=-1,y=-1,width=-1,height=-1)
    @staticmethod
    def grab_focus(node):return True
env["Atspi"].Component=NoScreenComponent
env["snapshot"]=lambda:[(ptnext,"button","próximo")]
env["state"]=lambda node,which:True
env["time"]=types.SimpleNamespace(time=lambda:1000,sleep=lambda _:None)
with tempfile.TemporaryDirectory() as td:
    env.update({"click_sequence":0,"__file__":str(pathlib.Path(td)/"FULL.PY")})
    env["activate"](ptnext,"next")
    req=json.loads((pathlib.Path(td)/"Q000001.TXT").read_text())
    assert req["bounds"] is None and req["focused"] is True
    report="GUI_FULL_PAGE=welcome\nGUI_FULL_FOCUS_VERIFIED=1:next"
    assert input_target(req,1,1001,(1280,800),report,0)==("space",None)
    for bad,ev,count in (
        (req,"GUI_FULL_PAGE=welcome",0),
        (dict(req,focused=False),report,0),
        (dict(req,bounds=[0,0,10,10]),report,0),
        (dict(req,key="ret"),report,0),
        (dict(req,label="erase data and install"),report,0),
        (req,report,1),
    ):
        try:input_target(bad,1,1001,(1280,800),ev,count)
        except AssertionError:pass
        else:raise AssertionError("Unsafe keyboard request accepted")
    env["state"]=lambda node,which:which!=4
    try:env["activate"](ptnext,"next")
    except AssertionError:pass
    else:raise AssertionError("Unfocused control accepted")
    assert not (pathlib.Path(td)/"Q000002.TXT").exists()
    env["state"]=lambda *args:True
    env["snapshot"]=lambda:[(ptnext,"button","próximo"),(button,"button","next")]
    try:env["activate"](ptnext,"next")
    except AssertionError:pass
    else:raise AssertionError("Ambiguous focus accepted")
    assert not (pathlib.Path(td)/"Q000002.TXT").exists()
print("QA_GUI_FOCUS_DISPATCH=pass")
