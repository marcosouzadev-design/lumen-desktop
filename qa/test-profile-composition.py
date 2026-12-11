#!/usr/bin/env python3
"""Execute the actual session-profile composition blocks without QEMU or disk writes."""
import ast,pathlib,subprocess
source=pathlib.Path(__file__).with_name("install-018a.py")
tree=ast.parse(source.read_text())
def one(nodes):
    assert len(nodes)==1
    return nodes[0]
def is_name(node,name):
    return isinstance(node,ast.Name) and node.id==name
session=one([n for n in ast.walk(tree) if isinstance(n,ast.Assign)
             and any(is_name(t,"session_probe") for t in n.targets)
             and isinstance(n.value,ast.Constant)])
profile=one([n for n in ast.walk(tree) if isinstance(n,ast.If) and is_name(n.test,"profile_trial")])
maintenance=one([n for n in ast.walk(tree) if isinstance(n,ast.If)
                 and isinstance(n.test,ast.BoolOp) and isinstance(n.test.op,ast.Or)
                 and len(n.test.values)==2 and is_name(n.test.values[0],"mandb_trial")
                 and is_name(n.test.values[1],"mandb_product")
                 and any(isinstance(x,ast.Assign) and any(is_name(t,"deferred") for t in x.targets) for x in n.body)])
code=compile(ast.Module(body=[profile,maintenance],type_ignores=[]),str(source),"exec")
probe="    check python3 /etc/lumen-qa/profile-idle.py\n"
for paired,restarted in ((False,False),(True,False),(True,True)):
    for mode in ("none","product","trial"):
        env={"pathlib":pathlib,"__file__":str(source),"session_probe":ast.literal_eval(session.value),
             "post_fixture":"","profile_trial":True,"layout_profile":paired,"layout_restart":restarted,
             "mandb_product":mode=="product","mandb_trial":mode=="trial"}
        exec(code,env)
        result=env["session_probe"]
        assert result.count(probe)==(3 if restarted else 2 if paired else 1)
        assert result.count("check python3 /etc/lumen-qa/mandb-defer.py ")==(0 if mode=="none" else 1)
        if paired:
            markers=["QA_LAYOUT_PROFILE_BEFORE_BEGIN",probe,"QA_LAYOUT_PROFILE_BEFORE_END",
                     "python3 /etc/lumen-qa/session-test.py\n","QA_LAYOUT_PROFILE_AFTER_BEGIN",
                     probe,"QA_LAYOUT_PROFILE_AFTER_END"]
            if restarted:
                markers += ["python3 /etc/lumen-qa/shell-restart.py\n","QA_LAYOUT_PROFILE_RESTART_BEGIN",
                            probe,"QA_LAYOUT_PROFILE_RESTART_END"]
            position=0
            for marker in markers:
                position=result.index(marker,position)+len(marker)
            if mode!="none":
                assert result.index("check python3 /etc/lumen-qa/mandb-defer.py ")<result.index(markers[0])
        elif mode!="none":
            assert result.index("check python3 /etc/lumen-qa/mandb-defer.py ")<result.index(probe)
        subprocess.run(["bash","-n"],input=result,text=True,check=True)
        print("QA_PROFILE_COMPOSITION_CASE=pass",paired,restarted,mode)
print("QA_PROFILE_COMPOSITION=pass (9 scenarios)")
