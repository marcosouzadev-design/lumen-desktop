#!/usr/bin/env python3
"""QA only: official FreshClam service, real unprivileged scans and offline persistence."""
import hashlib, json, os, pathlib, re, subprocess, pwd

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
# Create and read fixtures as the same unprivileged account that runs the scanner.
# Do not relax the service umask, file policy, SELinux, or the product scanner.
FIXTURE_SOURCE = "import os, pathlib, tempfile\nos.umask(0o077)\nhome=pathlib.Path.home()\nassert home.is_dir() and home.stat().st_uid==os.getuid()\nroot=pathlib.Path(tempfile.mkdtemp(prefix=\".lumen-av-qa-\",dir=home))\n(root/\"clean.txt\").write_text(\"Harmless Lumen antivirus test fixture\\n\")\n(root/\"eicar.txt\").write_bytes(b\"X5O!P%@AP[4\"+b\"\\\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*\")\nassert (root/\"eicar.txt\").stat().st_size==68\nprint(root)\n"
account=pwd.getpwnam("lumenqa")
assert account.pw_uid>0
user=["runuser","-u","lumenqa","--"]
root=pathlib.Path(require(user+["python3","-c",FIXTURE_SOURCE]))
assert root.parent==pathlib.Path(account.pw_dir) and root.name.startswith(".lumen-av-qa-")
assert root.is_dir() and not root.is_symlink()
try:
    assert root.stat().st_uid==account.pw_uid and (root.stat().st_mode & 0o777)==0o700
    clean=root/"clean.txt"
    sample=root/"eicar.txt"
    for file in (clean,sample):
        assert file.is_file() and not file.is_symlink()
        assert file.stat().st_uid==account.pw_uid and (file.stat().st_mode & 0o777)==0o600
        require(user+["test","-r",str(file)])
    require(user+["id","-Z"])
    require(["ls","-ldZ",str(root),str(clean),str(sample)])
    # Read the exact files as the scanner user without printing their contents.
    require(user+["sha256sum",str(clean),str(sample)])
    print("QA_AV_USER_FIXTURE=pass",flush=True)
    prefix=user+["/usr/bin/lumen-scan"]
    require(prefix+[str(clean)],timeout=120)
    print("QA_AV_CLEAN_SCAN=pass",flush=True)
    p=run(prefix+[str(sample)],timeout=120)
    assert p.returncode==1 and "eicar" in p.stdout.lower() and "FOUND" in p.stdout
    print("QA_AV_EICAR=pass",flush=True)
except Exception:
    run(["journalctl","-b","--no-pager","-g","avc:.*denied","-n","80"],timeout=30)
    raise
finally:
    require(user+["rm","-f","--",str(root/"clean.txt"),str(root/"eicar.txt")])
    require(user+["rmdir","--",str(root)])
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
