#!/usr/bin/env python3
"""Private offline VM only: upstream bootc local deployment/rollback pattern.
No signature claims, no registry, no change to the product update channel.
"""
import hashlib, json, os, pathlib, re, subprocess, tempfile

def run(*args, timeout=120):
    p=subprocess.run(args,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
    print("QA_ROLLBACK_COMMAND",args,"RC",p.returncode,p.stdout[-14000:],flush=True)
    assert p.returncode==0, args
    return p.stdout.strip()

def status():
    data=json.loads(subprocess.check_output(["bootc","status","--json"],text=True,timeout=60))
    return data["status"]

def digest(deployment):
    value=deployment["image"]["imageDigest"]
    assert re.fullmatch(r"sha256:[a-f0-9]{64}",value), value
    return value

def save(data):
    tmp=state.with_suffix(".tmp")
    with tmp.open("w") as f:
        os.fchmod(f.fileno(),0o600)
        json.dump(data,f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp,state)
    fd=os.open(state.parent,os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)

assert os.geteuid()==0
assert pathlib.Path("/etc/lumen-qa/first-boot.sh").is_file()
assert not pathlib.Path("/etc/lumen-qa/session-fixture-ready").exists()
assert "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split()
assert run("systemd-detect-virt")=="kvm"
assert not json.loads(run("ip","-j","route","show","default"))
assert not json.loads(run("ip","-6","-j","route","show","default"))
assert run("getenforce")=="Enforcing"
assert run("systemctl","is-active","firewalld")=="active"
assert "ro" in run("findmnt","-n","-o","OPTIONS","/").split(",")
state=pathlib.Path("/var/lib/lumen-qa-local-rollback.json")
datafile=pathlib.Path("/var/lib/lumen-qa-local-rollback-data.txt")
marker=pathlib.Path("/usr/share/lumen/qa-rollback-marker")
image="localhost/lumen-qa-rollback-derived:1"
boot=pathlib.Path("/proc/sys/kernel/random/boot_id").read_text().strip()
assert re.fullmatch(r"[0-9a-f-]{36}",boot)
st=status()
current=digest(st["booted"])
print("QA_ROLLBACK_BOOT_ID="+boot,flush=True)
print("QA_ROLLBACK_BOOT_DIGEST="+current,flush=True)
if not state.exists():
    assert not marker.exists() and not datafile.exists()
    assert not st.get("staged")
    original=st["booted"]["image"]
    token=os.urandom(32).hex()
    with datafile.open("x") as f:
        os.fchmod(f.fileno(),0o600)
        f.write(token)
        f.flush()
        os.fsync(f.fileno())
    # This upstream command reconstructs the running image in local container storage.
    run("bootc","image","copy-to-storage",timeout=900)
    run("podman","image","inspect","localhost/bootc")
    with tempfile.TemporaryDirectory(dir="/var/tmp",prefix="lumen-rollback-") as td:
        root=pathlib.Path(td)
        (root/"marker").write_text("Lumen offline rollback QA only\n")
        (root/"Containerfile").write_text("FROM localhost/bootc\nCOPY marker /usr/share/lumen/qa-rollback-marker\n")
        run("podman","build","--pull=never","--network=none","-t",image,td,timeout=600)
    run("bootc","switch","--transport","containers-storage",image,timeout=900)
    staged=status()
    assert digest(staged["booted"])==current and not marker.exists()
    target=digest(staged["staged"])
    assert target!=current
    save({"phase":1,"original":original,"target":target,"boot":boot,"data":hashlib.sha256(token.encode()).hexdigest()})
    print("QA_LOCAL_ROLLBACK=staged",flush=True)
else:
    saved=json.loads(state.read_text())
    assert saved["boot"]!=boot
    assert hashlib.sha256(datafile.read_bytes()).hexdigest()==saved["data"]
    if saved["phase"]==1:
        assert current==saved["target"]
        assert marker.read_text()=="Lumen offline rollback QA only\n"
        assert digest(st["rollback"])==saved["original"]["imageDigest"]
        run("bootc","rollback")
        after=status()
        assert digest(after["booted"])==current and after["rollbackQueued"] is True
        saved.update(phase=2,boot=boot)
        save(saved)
        print("QA_LOCAL_ROLLBACK=rollback-queued",flush=True)
    elif saved["phase"]==2:
        assert current==saved["original"]["imageDigest"] and st["booted"]["image"]==saved["original"]
        assert not marker.exists() and not st.get("staged")
        assert st["rollbackQueued"] is False
        print("QA_LOCAL_ROLLBACK=restored",flush=True)
    else:
        raise AssertionError("unexpected QA state")
