#!/usr/bin/env python3
"""Exercise real signed OCI transport over isolated TLS. Not a bootc guest test."""
import hashlib, io, json, os, pathlib, re, secrets, socket, subprocess, sys, tarfile, tempfile, time
here=pathlib.Path(__file__).resolve().parent.parent
out=pathlib.Path(sys.argv[1]).resolve()
out.mkdir(parents=True,exist_ok=True)

def run(*args, check=True):
    p=subprocess.run([str(x) for x in args],text=True,capture_output=True,timeout=180)
    print("QA_SIGN_COMMAND",args,"RC",p.returncode,flush=True)
    if p.stdout: print(p.stdout[-4000:],flush=True)
    if p.stderr: print(p.stderr[-4000:],flush=True)
    if check: assert p.returncode==0, args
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

def fingerprint(path): return hashlib.sha256(path.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory(prefix="lumen-signed-qa-") as td:
    root=pathlib.Path(td)
    root.chmod(0o700)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
    host=f"127.0.0.1:{port}"
    repo=host+"/lumen/updates"
    other=host+"/lumen/unapproved"
    certs=root/"certs"
    certs.mkdir()
    tlskey=root/"tls.key"
    ca=certs/"ca.crt"
    run("openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1","-keyout",tlskey,"-out",ca,
        "-subj","/CN=Lumen disposable QA","-addext","subjectAltName=IP:127.0.0.1","-addext","basicConstraints=critical,CA:TRUE")
    config=root/"registry.yml"
    config.write_text(f"version: 0.1\nlog:\n  level: info\nstorage:\n  filesystem:\n    rootdirectory: {root}/registry\nhttp:\n  addr: {host}\n  tls:\n    certificate: {ca}\n    key: {tlskey}\n")
    # No remote/public exposure; TLS verified with only the disposable test CA.
    with (out/"registry.log").open("w") as log:
        server=subprocess.Popen(["docker-registry","serve",str(config)],stdout=log,stderr=subprocess.STDOUT)
        try:
            for _ in range(40):
                if server.poll() is not None: raise RuntimeError("Registry exited")
                p=subprocess.run(["curl","--noproxy","*","--cacert",str(ca),"-fsS","https://"+host+"/v2/"],capture_output=True)
                if p.returncode==0: break
                time.sleep(1)
            else: raise RuntimeError("TLS registry not ready")
            regs=root/"registries.d"
            regs.mkdir()
            (regs/"qa.yaml").write_text(f"docker:\n  {host}:\n    use-sigstore-attachments: true\n")
            for name in ("trusted","untrusted"):
                pw=root/(name+".pass")
                pw.write_text(secrets.token_hex(32)+"\n")
                pw.chmod(0o600)
                run("skopeo","generate-sigstore-key","--output-prefix",root/name,"--passphrase-file",pw)
                (root/(name+".private")).chmod(0o600)
            trusted=root/"trusted.pub"
            assert fingerprint(trusted)!=fingerprint(root/"untrusted.pub")
            strict=root/"strict.json"
            result=run("python3",here/"features/updates/generate-trust-policy.py",repo,trusted)
            strict.write_text(result.stdout)
            assert json.loads(strict.read_text())["default"]==[{"type":"reject"}]
            # Only the publisher may read our local, generated OCI fixtures.
            # The client never uses this publishing policy.
            publisher=root/"publisher.json"
            publisher.write_text(json.dumps({"default":[{"type":"reject"}],
                "transports":{"oci":{"":[{"type":"insecureAcceptAnything"}]}}}))
            def skopeo(policy): return ["skopeo","--policy",policy,"--registries.d",regs]
            def push(tag, signer=None, target=repo):
                source=fixture(root,tag)
                args=skopeo(publisher)+["copy","--dest-tls-verify=true","--dest-cert-dir",certs,
                    "--dest-no-creds","--format","v2s2"]
                if signer:
                    args+=["--sign-by-sigstore-private-key",root/(signer+".private"),
                           "--sign-passphrase-file",root/(signer+".pass")]
                run(*args,source,"docker://"+target+":"+tag)
            push("signed","trusted")
            push("unsigned")
            push("wrong-key","untrusted")
            push("other","trusted",other)
            def pull(ref,name,expect,verify_ca=True):
                args=skopeo(strict)+["copy","--src-tls-verify=true","--src-no-creds"]
                if verify_ca: args+=["--src-cert-dir",certs]
                p=run(*args,"docker://"+ref,"dir:"+str(root/("pull-"+name)),check=False)
                if expect:
                    assert p.returncode==0,name
                else:
                    assert p.returncode!=0,name
                    message=(p.stderr+p.stdout).lower()
                    if verify_ca:
                        assert any(word in message for word in ("signature","rejected by policy","policy requirement")),message
                        assert "connection refused" not in message and "manifest unknown" not in message and "x509" not in message
                    else:
                        assert "x509" in message or "certificate" in message,message
                    assert not (root/("pull-"+name)/"manifest.json").exists()
                print("QA_SIGNATURE_CASE="+name+":pass",flush=True)
            pull(repo+":signed","trusted",True)
            # Verify the digest-addressed reference too, using the exact retrieved manifest.
            manifest=(root/"pull-trusted"/"manifest.json").read_bytes()
            digest="sha256:"+hashlib.sha256(manifest).hexdigest()
            pull(repo+"@"+digest,"trusted-digest",True)
            pull(repo+":unsigned","unsigned",False)
            pull(repo+":wrong-key","wrong-key",False)
            pull(other+":other","unapproved-repository",False)
            pull(repo+":signed","untrusted-tls",False,False)
            # Prove no transport error invalidated the negative cases.
            pull(repo+":signed","trusted-after-negative",True)
            (out/"result.json").write_text(json.dumps({"result":"pass","digest":digest,
                "scope":"disposable OCI registry and skopeo policy; bootc guest and production keys not tested",
                "cases":["trusted","trusted-digest","unsigned","wrong-key","unapproved-repository","untrusted-tls","trusted-after-negative"]},indent=2))
            print("QA_OCI_SIGNED_TRANSPORT=pass",flush=True)
        finally:
            server.terminate()
            try: server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()
