#!/usr/bin/env python3
"""Runner-only private registry and disposable signer. Never publish outside loopback."""
import json, pathlib, secrets, signal, socket, ssl, subprocess, sys, time, urllib.request, urllib.error
root, out = (pathlib.Path(p).resolve() for p in sys.argv[1:])
assert root.is_dir() and not any(root.iterdir())
root.chmod(0o700)
guest="10.0.2.100:5000"
repo="lumen/updates"
ca=root/"ca.crt"
client_certs=root/"client-certs"
client_certs.mkdir(mode=0o700)
def run(*args, timeout=120):
    subprocess.run([str(x) for x in args], check=True, timeout=timeout)
def stop(*_):
    raise SystemExit(0)
signal.signal(signal.SIGTERM, stop)
run("openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1","-keyout",root/"tls.key","-out",ca,
    "-subj","/CN=Lumen disposable VM QA","-addext","subjectAltName=IP:127.0.0.1,IP:10.0.2.100","-addext","basicConstraints=critical,CA:TRUE")
(root/"tls.key").chmod(0o600)
# Skopeo interprets every *.key in its cert-dir as a client TLS key.
# Only public CA material belongs in the client directory.
(client_certs/"ca.crt").write_bytes(ca.read_bytes())
assert sorted(p.name for p in client_certs.iterdir())==["ca.crt"]
pw=root/"trusted.pass"
pw.write_text(secrets.token_hex(32)+"\n")
pw.chmod(0o600)
run("skopeo","generate-sigstore-key","--output-prefix",root/"trusted","--passphrase-file",pw)
(root/"trusted.private").chmod(0o600)
# The installed Ubuntu registry service may already own port 5000.
# Select an available runner port; the guest keeps its fixed virtual address.
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
    sock.bind(("127.0.0.1",0))
    port=sock.getsockname()[1]
assert 1024 <= port <= 65535
host=f"127.0.0.1:{port}"
regs=root/"registries.d"
regs.mkdir()
(regs/"qa.yaml").write_text(f"docker:\n  {host}:\n    use-sigstore-attachments: true\n")
policy=root/"publisher.json"
policy.write_text(json.dumps({"default":[{"type":"reject"}],"transports":{"docker":{host+"/"+repo:[{"type":"insecureAcceptAnything"}]}}}))
config=root/"registry.yml"
config.write_text(f"version: 0.1\nlog:\n  level: info\nstorage:\n  filesystem:\n    rootdirectory: {root}/storage\nhttp:\n  addr: {host}\n  relativeurls: true\n  tls:\n    certificate: {ca}\n    key: {root/'tls.key'}\n")
context=ssl.create_default_context(cafile=str(ca))
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=context))
def exists(path):
    try:
        with opener.open("https://"+host+path, timeout=5) as response:
            return response.status==200
    except urllib.error.HTTPError as e:
        if e.code==404: return False
        raise
    except urllib.error.URLError:
        return False
with (out/"registry.log").open("w") as log:
    server=subprocess.Popen(["docker-registry","serve",str(config)],stdout=log,stderr=subprocess.STDOUT)
    try:
        for _ in range(45):
            assert server.poll() is None, "Registry terminated before TLS readiness; see registry.log"
            if exists("/v2/"): break
            time.sleep(1)
        else: raise RuntimeError("TLS registry not ready")
        (root/"port").write_text(str(port)+"\n")
        (root/"ready").touch()
        print("QA_REGISTRY_READY="+host,flush=True)
        for phase in ("a","b"):
            for _ in range(7200):
                assert server.poll() is None
                if exists("/v2/"+repo+"/manifests/request-"+phase): break
                time.sleep(1)
            else: raise RuntimeError("No QA publication request: "+phase)
            run("skopeo","--policy",policy,"--registries.d",regs,"copy","--preserve-digests",
                "--src-tls-verify=true","--dest-tls-verify=true","--src-cert-dir",client_certs,"--dest-cert-dir",client_certs,
                "--src-no-creds","--dest-no-creds","--sign-by-sigstore-private-key",root/"trusted.private",
                "--sign-passphrase-file",pw,"--sign-identity",guest+"/"+repo+":stable",
                "docker://"+host+"/"+repo+":request-"+phase,"docker://"+host+"/"+repo+":stable",timeout=900)
            (root/("published-"+phase)).touch()
            print("QA_HOST_SIGNED="+phase,flush=True)
        while server.poll() is None:
            time.sleep(1)
        raise RuntimeError("Registry terminated early")
    finally:
        server.terminate()
        try: server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()
