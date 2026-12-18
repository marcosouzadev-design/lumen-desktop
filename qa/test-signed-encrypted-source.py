#!/usr/bin/env python3
"""Exercise the exact QA Kickstart assembly without ISO, disks, network or QEMU."""
import ast
import os
import pathlib
import re
import secrets
import subprocess
import tempfile
from unittest.mock import patch

here = pathlib.Path(__file__).resolve().parent
source = here / "install-018a.py"
tree = ast.parse(source.read_text())
def assign_index(name):
    return next(i for i,n in enumerate(tree.body)
                if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == name for t in n.targets))
# Select explicitly by assignment names, never the filesystem/QEMU setup.
flags = ast.Module(body=tree.body[assign_index("upstream_trial"):assign_index("luks_passphrase")+1], type_ignores=[])
probe_start = assign_index("probe")
rollback_start = next(i for i,n in enumerate(tree.body) if i>probe_start and
                      isinstance(n,ast.If) and isinstance(n.test,ast.Name) and n.test.id=="rollback_trial")
assembly = ast.Module(body=tree.body[probe_start:rollback_start], type_ignores=[])
with tempfile.TemporaryDirectory(prefix="lumen-source-gate-") as td:
    fixture = pathlib.Path(td)
    (fixture/"ready").touch()
    (fixture/"port").write_text("12345")
    for name in ("ca.crt","trusted.pub"):
        (fixture/name).write_text("-----BEGIN QA FIXTURE-----\nTEST\n-----END QA FIXTURE-----\n")
    for mode in ("signed", "luks", "combined", "reject-repeat"):
        env = {"LUMEN_QA_BAKED_INSTALLER":"1","LUMEN_QA_OPTIONAL_AV":"1",
               "LUMEN_QA_SIGNED_FIXTURE":str(fixture),"LUMEN_QA_FUSION2":"1"}
        if mode in ("signed","combined","reject-repeat"):
            env["LUMEN_QA_SIGNED_BOOTC"]="1"
        if mode in ("luks","combined","reject-repeat"):
            env["LUMEN_QA_LUKS2"]="1"
        if mode=="reject-repeat":
            env["LUMEN_QA_LUKS2_REPEAT"]="1"
        scope = {"__file__":str(source),"os":os,"pathlib":pathlib,"secrets":secrets,
                 "subprocess":subprocess,"re":re,"password_hash":"QA_HASH"}
        # Clear only QA switches, not PATH; no actual VM or installer starts.
        base = {k:v for k,v in os.environ.items() if not k.startswith("LUMEN_QA_")}
        with patch.dict(os.environ, {**base,**env}, clear=True):
            try:
                exec(compile(flags,str(source),"exec"),scope)
            except AssertionError:
                assert mode=="reject-repeat",mode
                continue
            assert mode!="reject-repeat", "Conflicting two- and four-boot trial accepted"
            exec(compile(assembly,str(source),"exec"),scope)
        ks=scope["ks"]
        probe=re.search(r"<<'QA_PROBE'\n(.*?)^QA_PROBE$",ks,re.M|re.S).group(1)
        subprocess.run(["bash","-n"],input=probe,text=True,check=True)
        assert ("--encrypted --luks-version=luks2" in ks)==(mode in ("luks","combined"))
        assert ("QA_LUKS_PY" in probe)==(mode in ("luks","combined"))
        assert ("QA_SIGNED_PY" in probe)==(mode in ("signed","combined"))
        assert ("QA_PERSIST_PY" in probe)==(mode=="combined")
        if mode=="combined":
            assert probe.index("<<'QA_LUKS_PY'")<probe.index("<<'QA_PERSIST_PY'")<probe.index("<<'QA_SIGNED_PY'")
            assert probe.count('if test "$rc" -eq 0; then\n    sleep 20\n    systemctl poweroff')==1
print("QA_SIGNED_ENCRYPTED_SOURCE=pass")
