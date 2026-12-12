#!/usr/bin/env python3
"""Actual Restic round trip on disposable files; mock only the UI."""
import contextlib,hashlib,importlib.machinery,importlib.util,os,pathlib,subprocess,tempfile,unittest.mock as mock
p=pathlib.Path(__file__).resolve().parent.parent/"features/backup/lumen-backup"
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
