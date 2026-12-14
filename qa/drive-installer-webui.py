#!/usr/bin/env python3
"""Real WebUI through accessibility, only in the disposable QA Live VM."""
import json,os,pathlib,re,subprocess,time
import gi
gi.require_version("Atspi","2.0")
from gi.repository import Atspi, GLib

def command(*args):
    return subprocess.check_output(args,text=True,timeout=20).strip()
def guard():
    assert os.getuid()!=0 and command("id","-un")=="liveuser"
    cmdline=pathlib.Path("/proc/cmdline").read_text()
    assert "rd.live.image" in cmdline.split() and "systemd.debug_shell" not in cmdline
    assert command("getenforce")=="Enforcing"
    assert command("systemctl","is-active","firewalld")=="active"
    assert "SecureBoot enabled" in command("mokutil","--sb-state").splitlines()
    assert command("lsblk","-dn","-o","SERIAL","/dev/vda")=="LUMENGUIQA"
    for line in command("lsblk","-dn","-b","-o","NAME,TYPE,SIZE").splitlines():
        name,kind,size=line.split()
        if kind=="disk" and not name.startswith("zram"):
            assert (name=="vda" and int(size)==42949672960) or (name.startswith("sd") and int(size)==33554432),line
guard()
Atspi.init()
def norm(value):
    return " ".join((value or "").split()).casefold()
def labels(label):
    # Exact aliases from upstream pt_BR.po and RC7 welcome accessibility evidence.
    # Canonical QMP request labels remain English; unknown controls fail closed.
    label=norm(label)
    translations={
        "next": ("próximo",),
        "welcome": ("bem-vindo", "boas-vindas"),
        "destination": ("destinação", "destino"),
        "how would you like to install": ("como você gostaria de instalar",),
        "use entire disk": ("usar todo o disco",),
        "encryption": ("criptografia",),
        "encrypt my data": ("criptografar meus dados",),
        "review and install": ("revisar e instalar",),
        "erase data and install": ("apagar dados e instalar",),
        "installation type": ("tipo de instalação",),
        "storage": ("armazenamento",),
        "configuration is incomplete": ("a configuração está incompleta",),
        "i understand that all existing data will be erased": ("compreendo que todos os dados existentes serão apagados",),
        "i understand that all existing data will be erased from the selected disks": ("compreendo que todos os dados existentes serão apagados dos discos selecionados",),
        "successfully installed": ("instalado com sucesso",),
    }
    return (label,)+translations.get(label,())
def matches_label(name,label,prefix=False):
    return any(name==x or (prefix and name.startswith(x+" ")) for x in labels(label))
def walk(root):
    todo=[root]; seen=0
    while todo:
        node=todo.pop()
        if node is None:continue
        seen+=1
        assert seen<=2500,"Accessibility tree exceeds limit"
        yield node
        try:
            count=node.get_child_count()
            for i in range(min(count,250)-1,-1,-1):
                child=node.get_child_at_index(i)
                if child is not None:todo.append(child)
        except GLib.Error:continue
def state(node,which):
    return node.get_state_set().contains(which)
def snapshot():
    docs=[]
    for node in walk(Atspi.get_desktop(0)):
        try:
            if node.get_role_name() not in ("document web","document frame"):continue
            if not state(node,Atspi.StateType.SHOWING):continue
            if any(x in norm(node.get_name()) for x in ("installation","instalação","anaconda","fedora")):
                docs.append(node)
        except GLib.Error:continue
    assert len(docs)==1,("Expected one visible installer document",len(docs))
    items=[]
    for node in walk(docs[0]):
        try:
            if not state(node,Atspi.StateType.SHOWING):continue
            name=norm(node.get_name())
            role=node.get_role_name()
            if not name and role in ("text","paragraph","heading","label"):
                text=node.get_text_iface()
                if text is not None:
                    # GI may resolve get_text to the deprecated Accessible method.
                    name=norm(Atspi.Text.get_text(text,0,min(Atspi.Text.get_character_count(text),500)))
            items.append((node,role,name))
        except GLib.Error:continue
    return items
def page_text(items):
    return "\n".join(name for _,_,name in items if name)
def wait_for(predicate,label,timeout=90):
    deadline=time.monotonic()+timeout
    last=[]
    while time.monotonic()<deadline:
        try:
            last=snapshot()
            if predicate(last):
                print("GUI_FULL_PAGE="+label,flush=True)
                print("GUI_FULL_ACCESSIBLE",label,[(role,name[:180]) for _,role,name in last if name][:100],flush=True)
                return last
        except (AssertionError,GLib.Error) as e:
            print("GUI_FULL_WAIT",label,str(e)[:200],flush=True)
        time.sleep(2)
    print("GUI_FULL_LAST_ACCESSIBLE",label,[(role,name[:180]) for _,role,name in last if name][:100],flush=True)
    raise RuntimeError("Expected installer page not found: "+label)
def control(items,label,roles=("button","push button"),prefix=False):
    label=norm(label)
    matches=[]
    for node,role,name in items:
        if role in roles and matches_label(name,label,prefix):
            if state(node,Atspi.StateType.ENABLED) and state(node,Atspi.StateType.SENSITIVE):
                matches.append(node)
    assert len(matches)==1,("Ambiguous or missing enabled control",label,len(matches),[(role,name,state(node,Atspi.StateType.ENABLED),state(node,Atspi.StateType.SENSITIVE)) for node,role,name in items if name==label])
    return matches[0]
def focused_control(node,label,role):
    return (node.get_role_name()==role and
            matches_label(norm(node.get_name()),label,prefix=(label=="use entire disk")) and
            all(state(node,flag) for flag in (Atspi.StateType.SHOWING,
                Atspi.StateType.ENABLED,Atspi.StateType.SENSITIVE,Atspi.StateType.FOCUSED)))
def focus_for_input(node,component,label,role):
    if not focused_control(node,label,role):
        try:
            print("GUI_FULL_FOCUS_REQUEST",label,Atspi.Component.grab_focus(component),flush=True)
        except GLib.Error as e:
            print("GUI_FULL_FOCUS_ERROR",label,str(e)[:200],flush=True)
        for _ in range(10):
            if focused_control(node,label,role): break
            time.sleep(.2)
    assert focused_control(node,label,role),("No verified keyboard focus",label,role)
    # Validate a unique, live focused control in the actual installer document.
    focused=[(r,n) for obj,r,n in snapshot() if state(obj,Atspi.StateType.FOCUSED)]
    assert len(focused)==1 and focused[0][0]==role and matches_label(
        focused[0][1],label,prefix=(label=="use entire disk")),("Ambiguous keyboard focus",focused)
click_sequence=0
def activate(node,label):
    # Firefox exposed a valid enabled button but zero AT-SPI actions in R3.
    # Use only live accessibility bounds; the host supplies virtual USB input.
    global click_sequence
    for flag in (Atspi.StateType.SHOWING,Atspi.StateType.ENABLED,Atspi.StateType.SENSITIVE):
        assert state(node,flag),(label,flag)
    actual=norm(node.get_name())
    role=node.get_role_name()
    assert matches_label(actual,label,prefix=(label=="use entire disk")),(label,actual)
    component=node.get_component_iface()
    assert component is not None,label
    bounds=Atspi.Component.get_extents(component,Atspi.CoordType.SCREEN)
    x,y,width,height=map(int,(bounds.x,bounds.y,bounds.width,bounds.height))
    valid=x>=0 and y>=0 and width>=4 and height>=4
    if not valid:
        print("GUI_FULL_SCREEN_BOUNDS_UNAVAILABLE",label,(x,y,width,height),flush=True)
        focus_for_input(node,component,label,role)
    if label=="erase data and install":
        guard()
    click_sequence+=1
    assert click_sequence<=12
    data={"sequence":click_sequence,"label":label,"role":role,
          "bounds":[x,y,width,height] if valid else None,"created":int(time.time())}
    if not valid:
        # No arbitrary keyboard instructions in the request. Host may send only
        # Space, after the same semantic action gates and fresh focus marker.
        assert focused_control(node,label,role)
        data["focused"]=True
        print(f"GUI_FULL_FOCUS_VERIFIED={click_sequence}:{label}",flush=True)
    # Same private QA USB already used for the evidence. Host only reads it.
    root=pathlib.Path(__file__).resolve().parent
    name=f"Q{click_sequence:06d}.TXT"
    tmp=root/(name+".tmp")
    dest=root/name
    assert not dest.exists()
    print("GUI_FULL_CLICK_REQUEST",json.dumps(data),flush=True)
    tmp.write_text(json.dumps(data)+"\n")
    tmp.replace(dest)
    subprocess.run(["sync"],check=True)
def enabled_control(items,label,roles=("button","push button")):
    try:
        control(items,label,roles)
        return True
    except AssertionError:
        return False
def next_page(items):
    activate(control(items,"next"),"next")
def has(items,text):
    return any(x in page_text(items) for x in labels(text))
def target_visible(items):
    text=page_text(items)
    # Never accept another visible disk identity in the selected-destination
    # or review summary. The blank QA USB must not be a destination.
    return bool(re.search(r"\b(?:vda\d*|lumenguiqa)\b",text)) and not re.search(r"\b(?:sd[a-z]\d*|vd[b-z]\d*|nvme\d+n\d+(?:p\d+)?|mmcblk\d+(?:p\d+)?|lumenqa)\b",text)
def heading(items,text):
    return any(role=="heading" and any(x in name for x in labels(text)) for _,role,name in items)
def method_page(items):
    # Version 90 InstallationDestination and InstallationScenario headings.
    return heading(items,"destination") and heading(items,"how would you like to install") and target_visible(items)
def storage_page(items):
    return heading(items,"encryption") and has(items,"encrypt my data")
def review_page(items):
    return has(items,"review and install") and has(items,"erase data and install") and has(items,"installation type") and has(items,"storage") and target_visible(items) and not has(items,"configuration is incomplete")
def checked(items,label,roles):
    try:return state(control(items,label,roles,prefix=True),Atspi.StateType.CHECKED)
    except AssertionError:return False
def ready(predicate,label):
    return wait_for(lambda a:predicate(a) and enabled_control(a,"next"),label)
radio_roles=("radio button",)
check_roles=("check box","checkbox")
def welcome_page(items):
    # Both observed locales, without changing language or keyboard settings.
    return (heading(items,"welcome") and
            (has(items,"english (united states)") or
             (has(items,"português (brasil)") and
              any(role=="paragraph" and name=="br" for _,role,name in items))))
welcome=ready(welcome_page,"welcome")
next_page(welcome)
method=wait_for(lambda a:method_page(a) and has(a,"use entire disk"),"method")
radio=control(method,"use entire disk",radio_roles,prefix=True)
if not state(radio,Atspi.StateType.CHECKED):
    activate(radio,"use entire disk")
method=ready(lambda a:method_page(a) and checked(a,"use entire disk",radio_roles),"method-selected")
print("GUI_FULL_METHOD_DISPOSABLE_TARGET=pass",flush=True)
next_page(method)
storage=ready(storage_page,"storage")
encrypt=control(storage,"encrypt my data",check_roles,prefix=True)
assert not state(encrypt,Atspi.StateType.CHECKED),"Unexpected encryption state"
print("GUI_FULL_ENCRYPTION_OPTION=visible-unselected",flush=True)
next_page(storage)
review=wait_for(review_page,"review")
guard()
# Upstream 90 only renders this confirmation when existing partitions
# would be destroyed. Accept only its exact documented text, if present.
confirm_labels=("i understand that all existing data will be erased",
                "i understand that all existing data will be erased from the selected disks")
found=[label for _,role,name in review if role in check_roles for label in confirm_labels if matches_label(name,label)]
assert len(found)<=1,found
if found:
    confirm=control(review,found[0],check_roles)
    if not state(confirm,Atspi.StateType.CHECKED):
        activate(confirm,found[0])
    review=wait_for(lambda a:review_page(a) and checked(a,found[0],check_roles) and enabled_control(a,"erase data and install"),"review-confirmed")
else:
    review=wait_for(lambda a:review_page(a) and enabled_control(a,"erase data and install"),"review-ready")
guard()
print("GUI_FULL_REVIEW_DISPOSABLE_TARGET=pass",flush=True)
activate(control(review,"erase data and install"),"erase data and install")
wait_for(lambda a:heading(a,"successfully installed"),"success",timeout=1800)
guard()
print("GUI_FULL_INTERACTIVE_INSTALL=pass",flush=True)
subprocess.run(["sync"],check=True)
