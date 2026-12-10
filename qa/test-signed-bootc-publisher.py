#!/usr/bin/env python3
"""Exercise the actual runner publisher with tiny disposable OCI images, before ISO download."""
import hashlib, io, json, pathlib, subprocess, sys, tarfile, time
root=pathlib.Path(sys.argv[1]).resolve()
assert (root/"ready").is_file()
port=int((root/"port").read_text())
assert 1024 <= port <= 65535
host=f"127.0.0.1:{port}"
client_certs=root/"client-certs"
assert sorted(p.name for p in client_certs.iterdir())==["ca.crt"]
assert (client_certs/"ca.crt").read_bytes()==(root/"ca.crt").read_bytes()
print("QA_TLS_CLIENT_CA_ONLY=pass",flush=True)
repo=host+"/lumen/updates"
guest="10.0.2.100:5000/lumen/updates:stable"
def run(*args, check=True):
    p=subprocess.run([str(x) for x in args],text=True,capture_output=True,timeout=120)
    print("QA_PREFLIGHT_COMMAND",args,"RC",p.returncode,p.stdout[-4000:],p.stderr[-4000:],flush=True)
    if check: assert p.returncode==0,args
    return p
def jsonbytes(obj): return json.dumps(obj,separators=(",",":"),sort_keys=True).encode()
def fixture(root, name):
    # Self-contained OCI fixture, no upstream base, no executable, no network pull.
    path=root/name
    blobs=path/"blobs/sha256"
    blobs.mkdir(parents=True)
    def blob(data, media):
        digest=hashlib.sha256(data).hexdigest()
        (blobs/digest).write_bytes(data)
        return {"mediaType":media,"digest":"sha256:"+digest,"size":len(data)}
    stream=io.BytesIO()
    with tarfile.open(fileobj=stream,mode="w") as tar:
        payload=("Lumen signature QA fixture "+name+"\n").encode()
        member=tarfile.TarInfo("marker.txt")
        member.size=len(payload)
        member.mode=0o644
        tar.addfile(member,io.BytesIO(payload))
    raw=stream.getvalue()
    layer=blob(raw,"application/vnd.oci.image.layer.v1.tar")
    config=blob(jsonbytes({"architecture":"amd64","os":"linux","config":{},
        "rootfs":{"type":"layers","diff_ids":[layer["digest"]]},"history":[{"created_by":"Lumen QA fixture"}]}),
        "application/vnd.oci.image.config.v1+json")
    manifest=blob(jsonbytes({"schemaVersion":2,"mediaType":"application/vnd.oci.image.manifest.v1+json",
        "config":config,"layers":[layer]}),"application/vnd.oci.image.manifest.v1+json")
    manifest["annotations"]={"org.opencontainers.image.ref.name":"qa"}
    (path/"index.json").write_bytes(jsonbytes({"schemaVersion":2,"manifests":[manifest]}))
    (path/"oci-layout").write_text('{"imageLayoutVersion":"1.0.0"}')
    return "oci:"+str(path)+":qa"


publish=root/"preflight-push.json"
publish.write_text(json.dumps({"default":[{"type":"reject"}],"transports":{"oci":{"":[{"type":"insecureAcceptAnything"}]}}}))
strict=root/"preflight-pull.json"
# Verify the exact guest identity even though the runner connects via a different port.
strict.write_text(json.dumps({"default":[{"type":"reject"}],"transports":{"docker":{repo:[{"type":"sigstoreSigned","keyPath":str(root/"trusted.pub"),"signedIdentity":{"type":"exactReference","dockerReference":guest}}]}}}))
def copy(policy, source, dest, *extra):
    return run("skopeo","--policy",policy,"--registries.d",root/"registries.d","copy",*extra,source,dest,check=False)
def push(phase, tag):
    p=copy(publish,fixture(root,phase),"docker://"+repo+":"+tag,"--dest-tls-verify=true","--dest-cert-dir",client_certs,"--dest-no-creds","--format","v2s2")
    assert p.returncode==0
def pull(name, accepted):
    target=root/("pulled-"+name)
    p=copy(strict,"docker://"+repo+":stable","dir:"+str(target),"--src-tls-verify=true","--src-cert-dir",client_certs,"--src-no-creds")
    if accepted:
        assert p.returncode==0 and (target/"manifest.json").is_file()
        return hashlib.sha256((target/"manifest.json").read_bytes()).hexdigest()
    assert p.returncode!=0 and "signature" in p.stderr.lower(),p.stderr
    assert not (target/"manifest.json").exists()
push("unsigned","stable")
pull("unsigned",False)
print("QA_PREFLIGHT_UNSIGNED=blocked",flush=True)
digests=[]
for phase in ("a","b"):
    push("fixture-"+phase,"request-"+phase)
    for _ in range(90):
        if (root/("published-"+phase)).is_file(): break
        time.sleep(1)
    else: raise RuntimeError("Publisher did not complete phase "+phase)
    digests.append(pull(phase,True))
    print("QA_PREFLIGHT_SIGNED="+phase+":pass",flush=True)
assert digests[0]!=digests[1]
print("QA_SIGNED_PUBLISHER_PREFLIGHT=pass",flush=True)
