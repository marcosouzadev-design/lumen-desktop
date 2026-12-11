#!/usr/bin/env python3
"""QA only: official ClamAV OCI scanner, rootless, no daemon or host file mount."""
import os,pathlib,re,subprocess

IMAGE="docker.io/clamav/clamav:stable"
CLEAN=b"Harmless Lumen scanner QA fixture\n"
# Standard harmless EICAR detection fixture, not executable malware.
EICAR=b"X5O!P%@AP[4"+b"\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"
def run(args,timeout=60,expect=0,data=None):
    p=subprocess.run(args,input=data,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
    output=p.stdout.decode("utf-8",errors="replace")
    print("QA_CLAMAV_COMMAND",args,"RC",p.returncode,output[-6000:],flush=True)
    assert p.returncode==expect,(args,p.returncode)
    return output.strip()
def main():
    assert os.getuid()!=0 and os.environ.get("USER")=="lumenqa"
    assert pathlib.Path("/etc/lumen-qa/session-fixture-ready").is_file()
    assert "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split()
    assert ":initrc_t:" not in pathlib.Path("/proc/self/attr/current").read_text()
    assert run(["getenforce"])=="Enforcing"
    assert run(["systemctl","is-active","firewalld"])=="active"
    assert run(["podman","info","--format","{{.Host.Security.Rootless}}"])=="true"
    assert run(["podman","info","--format","{{.Host.Security.SELinuxEnabled}}"])=="true"
    # Public upstream image from official repository. TLS and normal local
    # container trust policy apply; record digest, not a production signature.
    run(["podman","pull","--tls-verify=true",IMAGE],timeout=900)
    digest=run(["podman","image","inspect","--format","{{index .RepoDigests 0}}",IMAGE])
    assert re.fullmatch(r"docker\.io/clamav/clamav@sha256:[0-9a-f]{64}",digest),digest
    print("QA_CLAMAV_IMAGE_DIGEST="+digest,flush=True)
    # Scan bytes on stdin, no host mounts, no network, no persistent service.
    cmd=["podman","run","--rm","-i","--pull=never","--network=none","--read-only",
         "--cap-drop=all","--security-opt=no-new-privileges","--user","65534:65534",
         "--entrypoint","clamscan",digest]
    version=run(cmd+["--version"],timeout=120)
    assert re.search(r"ClamAV [^/\s]+/\d+/",version),version
    print("QA_CLAMAV_DATABASE_VERSION="+version,flush=True)
    clean=run(cmd+["-"],timeout=240,data=CLEAN)
    assert re.search(r"Infected files:\s+0\b",clean),clean
    assert re.search(r"Scanned files:\s+1\b",clean),clean
    assert re.search(r"Known viruses:\s+[1-9]\d*",clean),clean
    print("QA_CLAMAV_CLEAN=pass",flush=True)
    assert len(EICAR)==68
    infected=run(cmd+["-"],timeout=240,expect=1,data=EICAR)
    assert "FOUND" in infected and "eicar" in infected.lower(),infected
    assert re.search(r"Infected files:\s+1\b",infected),infected
    print("QA_CLAMAV_EICAR=pass",flush=True)
    assert run(["podman","ps","--all","--quiet"])==""
    assert run(["getenforce"])=="Enforcing"
    assert run(["systemctl","is-active","firewalld"])=="active"
    print("QA_CLAMAV_ROOTLESS_SCAN=pass",flush=True)
if __name__=="__main__":
    main()
