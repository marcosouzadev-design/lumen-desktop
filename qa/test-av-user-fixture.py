#!/usr/bin/env python3
"""Run the exact guest fixture generator in a private temporary HOME."""
import ast, os, pathlib, subprocess, tempfile
tree=ast.parse(pathlib.Path(__file__).with_name("verify-installed-av-online.py").read_text())
nodes=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="FIXTURE_SOURCE" for t in n.targets)]
assert len(nodes)==1
source=ast.literal_eval(nodes[0].value)
with tempfile.TemporaryDirectory(prefix="lumen-av-fixture-test-") as td:
    env=dict(os.environ,HOME=td)
    p=subprocess.run(["python3","-c",source],text=True,capture_output=True,check=True,env=env)
    root=pathlib.Path(p.stdout.strip())
    assert root.parent==pathlib.Path(td) and root.name.startswith(".lumen-av-qa-")
    assert root.stat().st_uid==os.getuid() and root.stat().st_mode & 0o777==0o700
    for f in (root/"clean.txt",root/"eicar.txt"):
        assert f.stat().st_uid==os.getuid() and f.stat().st_mode & 0o777==0o600
        assert f.read_bytes()
    assert (root/"eicar.txt").stat().st_size==68
    assert (root/"clean.txt").read_text()=="Harmless Lumen antivirus test fixture\n"
    print("QA_AV_USER_FIXTURE_SOURCE=pass")
