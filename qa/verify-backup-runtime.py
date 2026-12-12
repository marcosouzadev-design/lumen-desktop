#!/usr/bin/env python3
"""Actual Restic round trip on disposable files; mock only the UI."""
import contextlib,hashlib,importlib.machinery,importlib.util,os,pathlib,subprocess,tempfile,unittest.mock as mock
assert os.getuid()!=0 and os.environ.get("USER")=="lumenqa"
assert pathlib.Path("/etc/lumen-qa/session-fixture-ready").is_file()
assert "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split()
p=pathlib.Path("/usr/libexec/lumen/lumen-backup.py")
assert p.is_file()
assert os.access("/usr/bin/lumen-backup",os.X_OK)
assert subprocess.check_output(["getenforce"],text=True).strip()=="Enforcing"
assert subprocess.check_output(["systemctl","is-active","firewalld"],text=True).strip()=="active"
print("QA_BACKUP_RESTIC_VERSION="+subprocess.check_output(["restic","version"],text=True).strip(),flush=True)
loader=importlib.machinery.SourceFileLoader("backup",str(p))
spec=importlib.util.spec_from_loader(loader.name,loader)
m=importlib.util.module_from_spec(spec); loader.exec_module(m)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory(prefix="lumen-backup-test-") as tmp:
    root=pathlib.Path(tmp); repo=root/"repo"; source=root/"source"; output=root/"output"
    for folder in (repo,source,output):folder.mkdir()
    data=source/"teste com espaço.txt";data.write_bytes(b"LUMEN BACKUP FIXTURE\n")
    existing=output/"preservar.txt";existing.write_text("must stay")
    expected=digest(data)
    assert m.disjoint(repo,source) and not m.disjoint(repo,repo/"nested") and not m.disjoint(repo,root)
    try:m.require_empty(output)
    except ValueError:pass
    else:raise AssertionError("Nonempty folder accepted for init")
    try:m.require_repo(repo)
    except ValueError:pass
    else:raise AssertionError("Uninitialized repo accepted")
    # Use real subprocess execution except KDialog, never expose a password
    # in process arguments or logs. Temporary repository and data only.
    real=subprocess.run
    def run(args,*a,**kw):
        if args[0]=="kdialog":return subprocess.CompletedProcess(args,0,"")
        assert args[0]=="restic"
        assert "fixture-secret" not in " ".join(args)
        assert "RESTIC_PASSWORD" not in kw["env"]
        assert len(kw["pass_fds"])==1
        return real(args,*a,**kw)
    with mock.patch.object(m.subprocess,"run",side_effect=run):
        m.restic(repo,"fixture-secret",["init"])
        m.require_repo(repo)
        m.restic(repo,"fixture-secret",["backup","--one-file-system","--",str(source)])
        raw=m.restic(repo,"fixture-secret",["snapshots","--json"],capture=True)
        import json
        snapshots=json.loads(raw)
        assert len(snapshots)==1
        ident=snapshots[0]["id"]
        with mock.patch.object(m,"dialog",return_value=ident):assert m.snapshot_menu(raw)==ident
        with mock.patch.object(m,"dialog",return_value="latest"):
            try:m.snapshot_menu(raw)
            except m.Cancel:pass
            else:raise AssertionError("Unverified snapshot accepted")
        try:m.restic(repo,"incorrect",["snapshots","--json"],capture=True)
        except RuntimeError:pass
        else:raise AssertionError("Wrong password accepted")
        target=pathlib.Path(tempfile.mkdtemp(prefix="Lumen-restauracao-",dir=output))
        m.restic(repo,"fixture-secret",["restore",ident,"--target",str(target)])
        restored=target/str(data).lstrip("/")
        assert restored.is_file() and digest(restored)==expected
        assert digest(data)==expected and existing.read_text()=="must stay"
        m.restic(repo,"fixture-secret",["check","--read-data"])
print("QA_BACKUP_RESTIC_ROUNDTRIP=pass")
print("QA_BACKUP_RESTORE_PRESERVATION=pass")
print("QA_BACKUP_PASSWORD_REJECTION=pass")
# Validate the shipped launcher and real menu in the active graphical session.
# The actual KDialog is started, observed, then only our own process is stopped.
import time,signal
assert pathlib.Path("/usr/bin/lumen-backup").read_text().splitlines()[-1]=="exec /usr/bin/python3 /usr/libexec/lumen/lumen-backup.py"
env=dict(os.environ,QT_QPA_PLATFORM="wayland")
import stat
runtime=pathlib.Path(env["XDG_RUNTIME_DIR"])
sockets=[p.name for p in runtime.glob("wayland-*") if stat.S_ISSOCK(p.stat().st_mode)]
assert len(sockets)==1,sockets
env["WAYLAND_DISPLAY"]=sockets[0]
with tempfile.TemporaryDirectory(prefix="lumen-backup-gui-") as tmp:
    with (pathlib.Path(tmp)/"menu.log").open("w+") as log:
        proc=subprocess.Popen(["/usr/bin/lumen-center","--action","backup"],env=env,stdout=log,stderr=log,start_new_session=True)
        try:
            found=False
            for _ in range(20):
                assert proc.poll() is None,"Backup launcher exited before menu"
                children=pathlib.Path("/proc",str(proc.pid),"task",str(proc.pid),"children").read_text().split()
                for child in children:
                    try:args=pathlib.Path("/proc",child,"cmdline").read_bytes().split(b"\0")
                    except FileNotFoundError:continue
                    if any(b"kdialog" in a for a in args[:1]) and b"--menu" in args:
                        assert any(b"Lumen Backup" in a for a in args)
                        found=True
                if found:break
                time.sleep(.5)
            assert found,"No real KDialog backup menu process"
            time.sleep(3)
            assert proc.poll() is None
            print("QA_BACKUP_MENU_PROCESS=pass",flush=True)
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid,signal.SIGTERM)
                try:proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=10)
        log.seek(0);print("QA_BACKUP_MENU_LOG",log.read()[-4000:],flush=True)
print("QA_BACKUP_INSTALLED=pass",flush=True)
