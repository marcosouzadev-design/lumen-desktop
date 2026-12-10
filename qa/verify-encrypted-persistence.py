#!/usr/bin/env python3
"""QA only: persist a random token under /var on the encrypted root."""
import hashlib, json, os, pathlib, secrets, subprocess, re
assert os.geteuid()==0
assert pathlib.Path("/etc/lumen-qa/first-boot.sh").is_file()
assert "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split()
assert not pathlib.Path("/etc/lumen-qa/session-fixture-ready").exists()
def backing(path):
    return subprocess.check_output(["findmnt","-n","-o","SOURCE","-T",path],text=True).strip().split("[",1)[0]
root = backing("/sysroot")
var = backing("/var/lib")
assert os.path.realpath(root)==os.path.realpath(var), (root,var)
boot_id=pathlib.Path("/proc/sys/kernel/random/boot_id").read_text().strip()
assert re.fullmatch(r"[0-9a-f-]{36}",boot_id)
print("QA_PERSIST_BOOT_ID="+boot_id,flush=True)
path=pathlib.Path("/var/lib/lumen-qa-encrypted-persistence.json")
if not path.exists():
    token=secrets.token_hex(32)
    payload={"boot":boot_id,"token":token,"digest":hashlib.sha256(token.encode()).hexdigest()}
    with path.open("x") as out:
        os.fchmod(out.fileno(),0o600)
        json.dump(payload,out)
        out.flush()
        os.fsync(out.fileno())
    directory=os.open(path.parent,os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    print("QA_ENCRYPTED_PERSISTENCE=created",flush=True)
else:
    payload=json.loads(path.read_text())
    assert payload["boot"]!=boot_id
    assert hashlib.sha256(payload["token"].encode()).hexdigest()==payload["digest"]
    print("QA_ENCRYPTED_PERSISTENCE=verified",flush=True)
