#!/usr/bin/env python3
"""QA only: official FreshClam service, real unprivileged scans and offline persistence."""
import hashlib, json, os, pathlib, re, subprocess, tempfile

def run(args, timeout=60):
    p = subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    print("QA_AV_COMMAND", args, "RC", p.returncode, p.stdout[-6000:], flush=True)
    return p

def require(args, timeout=60):
    p=run(args,timeout)
    assert p.returncode==0, args
    return p.stdout.strip()

assert os.geteuid()==0
assert pathlib.Path("/etc/lumen-qa/first-boot.sh").is_file()
assert "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split()
assert require(["getenforce"])=="Enforcing"
require(["systemctl","is-active","firewalld"])
service="lumen-av-update.service"
state=pathlib.Path("/var/lib/lumen-qa-av-state.json")
boot=pathlib.Path("/proc/sys/kernel/random/boot_id").read_text().strip()
assert re.fullmatch(r"[0-9a-f-]{36}",boot)
print("QA_AV_BOOT_ID="+boot,flush=True)
config=pathlib.Path("/etc/freshclam.conf").read_text().splitlines()
for expected in ("DatabaseDirectory /var/lib/clamav","DatabaseMirror database.clamav.net","DatabaseOwner clamupdate","TestDatabases yes"):
    assert expected in config
for prop,expected in (("User","clamupdate"),("NoNewPrivileges","yes"),("ProtectSystem","strict")):
    assert require(["systemctl","show",service,"-p",prop,"--value"])==expected
require(["systemctl","is-enabled","lumen-av-update.timer"])
online=not state.exists()
if online:
    # No custom mirror, manual database injection, TLS bypass or fallback updater.
    require(["getent","ahostsv4","database.clamav.net"],timeout=40)
    try:
        require(["systemctl","start",service],timeout=630)
    finally:
        run(["journalctl","-b","-u",service,"--no-pager","-n","100"])
    assert require(["systemctl","show",service,"-p","Result","--value"])=="success"
    assert require(["systemctl","show",service,"-p","ExecMainStatus","--value"])=="0"
else:
    assert not json.loads(require(["ip","-j","route","show","default"]))
    assert not json.loads(require(["ip","-6","-j","route","show","default"]))
    print("QA_AV_OFFLINE_NO_DEFAULT_ROUTE=pass",flush=True)
db=pathlib.Path("/var/lib/clamav")
hashes={}
for name in ("main","daily","bytecode"):
    candidates=[db/(name+ext) for ext in (".cvd",".cld") if (db/(name+ext)).is_file()]
    assert len(candidates)==1,(name,candidates)
    file=candidates[0]
    assert file.stat().st_size>0
    with file.open("rb") as stream:
        hashes[file.name]=hashlib.file_digest(stream,"sha256").hexdigest()
digest=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()
print("QA_AV_DB_SET_SHA256="+digest,flush=True)
require(["runuser","-u","lumenqa","--","/usr/bin/lumen-av","status"])
# Standard harmless EICAR antivirus test string; never execute any fixture.
with tempfile.TemporaryDirectory(prefix="lumen-av-qa-") as td:
    root=pathlib.Path(td)
    root.chmod(0o755)
    clean=root/"clean.txt"
    clean.write_text("Harmless Lumen antivirus test fixture\n")
    sample=root/"eicar.txt"
    sample.write_bytes(b"X5O!P%@AP[4"+b"\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*")
    prefix=["runuser","-u","lumenqa","--","/usr/bin/lumen-scan"]
    require(prefix+[str(clean)],timeout=120)
    p=run(prefix+[str(sample)],timeout=120)
    assert p.returncode==1 and "Eicar" in p.stdout.title() and "FOUND" in p.stdout
    print("QA_AV_EICAR=pass",flush=True)
assert require(["getenforce"])=="Enforcing"
require(["systemctl","is-active","firewalld"])
assert not require(["systemctl","--failed","--no-legend","--plain"])
if online:
    with state.open("x") as stream:
        os.fchmod(stream.fileno(),0o600)
        json.dump({"boot":boot,"digest":digest},stream)
        stream.flush()
        os.fsync(stream.fileno())
    print("QA_AV_INSTALLED=online-update:pass",flush=True)
else:
    prior=json.loads(state.read_text())
    assert prior["boot"]!=boot and prior["digest"]==digest
    print("QA_AV_INSTALLED=offline-persistence:pass",flush=True)
