#!/usr/bin/env python3
"""Four-boot test on a disposable installed VM, never a production channel."""
import hashlib, json, os, pathlib, re, ssl, subprocess, tempfile, time, urllib.request, urllib.error
CA=QA_CA_PEM
PUB=QA_PUB_PEM
host="10.0.2.100:5000"
repo=host+"/lumen/updates"
stable=repo+":stable"
state=pathlib.Path("/var/lib/lumen-qa-signed-bootc.json")
data=pathlib.Path("/var/lib/lumen-qa-signed-data.txt")
marker=pathlib.Path("/usr/share/lumen/qa-signed-marker")
policy=pathlib.Path("/etc/containers/policy.json")
key=pathlib.Path("/etc/containers/lumen-qa-signing.pub")
cert=pathlib.Path("/etc/containers/certs.d")/host/"ca.crt"
regs=pathlib.Path("/etc/containers/registries.d/lumen-qa-signed.yaml")
expected_policy={"default":[{"type":"reject"}],"transports":{"docker":{repo:[{"type":"sigstoreSigned","keyPath":str(key),"signedIdentity":{"type":"matchRepoDigestOrExact"}}]}}}
def run(*args, timeout=120, check=True):
    p=subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    print("QA_SIGNED_COMMAND",args,"RC",p.returncode,p.stdout[-12000:],flush=True)
    if check: assert p.returncode==0, args
    return p
def status():
    return json.loads(subprocess.check_output(["bootc","status","--json"],text=True,timeout=60))["status"]
def digest(deployment):
    d=deployment["image"]["imageDigest"]
    assert re.fullmatch(r"sha256:[a-f0-9]{64}",d),d
    return d
def save(obj):
    tmp=state.with_suffix(".tmp")
    with tmp.open("w") as f:
        os.fchmod(f.fileno(),0o600)
        json.dump(obj,f)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp,state)
    fd=os.open(state.parent,os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)
ctx=ssl.create_default_context(cadata=CA)
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPSHandler(context=ctx))
media="application/vnd.docker.distribution.manifest.v2+json"
def request(tag, payload=None):
    url="https://"+host+"/v2/lumen/updates/manifests/"+tag
    req=urllib.request.Request(url,data=payload,headers={"Accept":media+", application/vnd.oci.image.manifest.v1+json","Content-Type":media},
        method="GET" if payload is None else "PUT")
    with opener.open(req,timeout=30) as r:
        return r.read()
def manifest_digest(tag):
    return "sha256:"+hashlib.sha256(request(tag)).hexdigest()
def wait_signed(target):
    for _ in range(240):
        try:
            if manifest_digest("stable")==target:
                request(target.replace(":","-")+".sig")
                return
        except urllib.error.URLError:
            pass
        time.sleep(3)
    raise RuntimeError("Expected signed registry manifest not available")
def negative(args, current):
    before=status()
    assert digest(before["booted"])==current and not before.get("staged")
    p=run(*args,timeout=900,check=False)
    assert p.returncode!=0
    msg=p.stdout.lower()
    assert "signature" in msg or "rejected by policy" in msg or "policy requirement" in msg,msg
    assert not any(x in msg for x in ("connection refused","manifest unknown","x509","certificate signed by unknown"))
    after=status()
    assert after==before, "Failed update changed deployment state"
    print("QA_BOOTC_UNSIGNED_REJECTED=pass",flush=True)
assert os.geteuid()==0 and pathlib.Path("/etc/lumen-qa/first-boot.sh").is_file()
assert "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split()
assert run("systemd-detect-virt").stdout.strip()=="kvm"
assert run("getenforce").stdout.strip()=="Enforcing"
assert run("systemctl","is-active","firewalld").stdout.strip()=="active"
assert "ro" in run("findmnt","-n","-o","OPTIONS","/").stdout.strip().split(",")
boot=pathlib.Path("/proc/sys/kernel/random/boot_id").read_text().strip()
st=status()
current=digest(st["booted"])
print("QA_SIGNED_BOOT_ID="+boot,flush=True)
print("QA_SIGNED_BOOT_DIGEST="+current,flush=True)
if not state.exists():
    assert not marker.exists() and not data.exists() and not st.get("staged")
    assert not any(p.exists() for p in (key,cert,regs))
    # Verify the sole reachable service before writing fixtures. Live has no NIC.
    for _ in range(60):
        try:
            with opener.open("https://"+host+"/v2/",timeout=5) as r:
                assert r.status==200
            break
        except urllib.error.URLError:
            time.sleep(2)
    else: raise RuntimeError("Private TLS registry unreachable")
    # Build both local candidates before strict policy is installed. No external pulls.
    cert.parent.mkdir(parents=True,exist_ok=True)
    cert.write_text(CA)
    run("restorecon","-RF",str(cert.parent))
    token=os.urandom(32)
    with data.open("xb") as f:
        os.fchmod(f.fileno(),0o600)
        f.write(token)
        f.flush()
        os.fsync(f.fileno())
    run("bootc","image","copy-to-storage",timeout=900)
    run("podman","image","inspect","localhost/bootc")
    targets={}
    for phase in ("a","b"):
        image="localhost/lumen-qa-signed-"+phase+":1"
        with tempfile.TemporaryDirectory(dir="/var/tmp",prefix="lumen-signed-") as td:
            p=pathlib.Path(td)
            (p/"marker").write_text(phase+"\n")
            (p/"Containerfile").write_text("FROM localhost/bootc\nCOPY marker /usr/share/lumen/qa-signed-marker\n")
            run("podman","build","--pull=never","--network=none","-t",image,td,timeout=600)
        run("podman","push","--tls-verify=true","--format=v2s2",image,"docker://"+repo+":candidate-"+phase,timeout=1000)
        targets[phase]=manifest_digest("candidate-"+phase)
    assert len({current,*targets.values()})==3
    key.write_text(PUB)
    regs.parent.mkdir(parents=True,exist_ok=True)
    regs.write_text("docker:\n  "+host+":\n    use-sigstore-attachments: true\n")
    policy.write_text(json.dumps(expected_policy))
    run("restorecon","-v",str(key),str(regs),str(policy))
    # The host signer has not yet received a request, so candidate A is unsigned.
    negative(("bootc","switch","--enforce-container-sigpolicy",repo+":candidate-a"),current)
    request("request-a",request("candidate-a"))
    wait_signed(targets["a"])
    run("bootc","switch","--enforce-container-sigpolicy",stable,timeout=900)
    st=status()
    assert digest(st["booted"])==current and digest(st["staged"])==targets["a"] and not marker.exists()
    save({"phase":1,"boot":boot,"original":current,"a":targets["a"],"b":targets["b"],
          "data":hashlib.sha256(token).hexdigest()})
    print("QA_SIGNED_BOOTC=switch-staged",flush=True)
else:
    saved=json.loads(state.read_text())
    assert saved["boot"]!=boot
    assert hashlib.sha256(data.read_bytes()).hexdigest()==saved["data"]
    assert json.loads(policy.read_text())==expected_policy and key.read_text()==PUB and cert.read_text()==CA
    assert not st.get("staged")
    if saved["phase"]==1:
        assert current==saved["a"] and marker.read_text()=="a\n"
        assert digest(st["rollback"])==saved["original"]
        # Change the tracked tag to the unsigned B manifest; no policy bypass.
        request("stable",request("candidate-b"))
        assert manifest_digest("stable")==saved["b"]
        negative(("bootc","upgrade"),current)
        request("request-b",request("candidate-b"))
        wait_signed(saved["b"])
        run("bootc","upgrade",timeout=900)
        st=status()
        assert digest(st["booted"])==current and digest(st["staged"])==saved["b"]
        assert marker.read_text()=="a\n"
        saved.update(phase=2,boot=boot)
        save(saved)
        print("QA_SIGNED_BOOTC=upgrade-staged",flush=True)
    elif saved["phase"]==2:
        assert current==saved["b"] and marker.read_text()=="b\n"
        assert digest(st["rollback"])==saved["a"]
        run("bootc","rollback")
        after=status()
        assert digest(after["booted"])==current and after["rollbackQueued"] is True
        saved.update(phase=3,boot=boot)
        save(saved)
        print("QA_SIGNED_BOOTC=rollback-queued",flush=True)
    elif saved["phase"]==3:
        assert current==saved["a"] and marker.read_text()=="a\n"
        assert st["rollbackQueued"] is False
        print("QA_SIGNED_BOOTC=restored",flush=True)
    else:
        raise AssertionError("Unexpected QA state")
