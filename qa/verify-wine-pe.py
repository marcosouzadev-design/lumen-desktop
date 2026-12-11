#!/usr/bin/env python3
"""QA-only independent Windows PE on a user-installed Wine Flatpak.
The original PE is compiled on the host and injected into the disposable guest.
No untrusted EXE, real user files, system install or weakened signature policy.
"""
import base64, hashlib, os, pathlib, re, subprocess, tempfile

APP="org.winehq.Wine"
PAYLOAD="@@LUMEN_PE_BASE64@@"
EXPECTED_SHA="@@LUMEN_PE_SHA256@@"
MARKER="LUMEN_QA_WINDOWS_PE_EXECUTED"

def run(args,timeout=45,expect=0):
    p=subprocess.run(args,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
    print("QA_WINE_COMMAND",args,"RC",p.returncode,p.stdout[-5000:],flush=True)
    assert p.returncode==expect,(args,p.returncode)
    return p.stdout

def main():
    assert os.getuid()!=0 and os.environ.get("USER")=="lumenqa"
    assert pathlib.Path("/etc/lumen-qa/session-fixture-ready").is_file()
    assert "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split()
    assert ":initrc_t:" not in pathlib.Path("/proc/self/attr/current").read_text()
    assert run(["getenforce"]).strip()=="Enforcing"
    assert run(["systemctl","is-active","firewalld"]).strip()=="active"
    home=pathlib.Path.home()
    assert home.stat().st_uid==os.getuid()
    payload=base64.b64decode(PAYLOAD,validate=True)
    assert 0<len(payload)<=65536 and payload[:2]==b"MZ"
    assert hashlib.sha256(payload).hexdigest()==EXPECTED_SHA
    print("QA_WINE_PE_SHA256="+EXPECTED_SHA,flush=True)
    # Official Flathub remote with normal signature verification. Do not use
    # --no-gpg-verify or disable TLS; log selected ref and installed commit.
    run(["flatpak","remote-add","--user","--if-not-exists","flathub","https://dl.flathub.org/repo/flathub.flatpakrepo"],timeout=90)
    listing=run(["flatpak","remote-ls","--user","--app","--arch=x86_64","--columns=ref","flathub"],timeout=180)
    refs=re.findall(r"^(?:app/)?org\.winehq\.Wine/x86_64/(stable-\d{2}\.\d{2})$",listing,re.M)
    assert refs,"No supported versioned stable Wine branch"
    branch=max(refs,key=lambda x:tuple(map(int,x.split("-")[1].split("."))))
    ref=APP+"/x86_64/"+branch
    print("QA_WINE_REF="+ref,flush=True)
    run(["flatpak","install","--user","--noninteractive","-y","flathub",ref],timeout=1200)
    commit=run(["flatpak","info","--user","--show-commit",ref]).strip()
    assert re.fullmatch("[0-9a-f]{64}",commit),commit
    print("QA_WINE_COMMIT="+commit,flush=True)
    appdata=home/".var/app"/APP/"data"
    appdata.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="lumen-qa-",dir=appdata) as td:
        folder=pathlib.Path(td)
        exe=folder/"fixture.exe"
        exe.write_bytes(payload)
        # Remove broad inherited filesystem access and network for execution;
        # permit only the app's own data directory (default sandbox access).
        # No persistent override and no permissions granted to arbitrary files.
        cmd=["flatpak","run","--user","--branch="+branch,"--unshare=network",
             "--nofilesystem=host:reset","--env=WINEPREFIX="+str(folder/"prefix"),
             "--env=WINEDEBUG=-all","--env=WINEDLLOVERRIDES=mscoree,mshtml=",
             "--command=wine",APP]
        # Verify actual namespace isolation rather than trusting command-line flags.
        # The canary contains no secrets and is deleted after the probe.
        with tempfile.TemporaryDirectory(prefix=".lumen-sandbox-canary-",dir=home) as outside:
            canary=pathlib.Path(outside)/"outside.txt"
            canary.write_text("Lumen harmless sandbox boundary fixture\n")
            assert canary.is_file()
            hostnet=os.readlink("/proc/self/ns/net")
            shellcmd=cmd.copy()
            shellcmd[shellcmd.index("--command=wine")]="--command=sh"
            isolated=run(shellcmd+["-ec",'test -f "$1"; test ! -e "$2"; test ! -e "/run/host$2"; readlink /proc/self/ns/net; echo QA_SANDBOX_FILESYSTEM=pass',"sh",str(exe),str(canary)],timeout=60)
            nets=[line for line in isolated.splitlines() if re.fullmatch(r"net:\[\d+\]",line)]
            assert len(nets)==1 and nets[0]!=hostnet,(hostnet,nets)
            assert "QA_SANDBOX_FILESYSTEM=pass" in isolated.splitlines()
            assert canary.read_text()=="Lumen harmless sandbox boundary fixture\n"
            print("QA_SANDBOX_NETWORK_NAMESPACE=pass",flush=True)
            print("QA_SANDBOX_HOST_CANARY=pass",flush=True)
        run(cmd+["--version"],timeout=60)
        result=run(cmd+[str(exe)],timeout=180,expect=42)
        assert MARKER in result.splitlines(),result
        assert hashlib.sha256(exe.read_bytes()).hexdigest()==EXPECTED_SHA
        print("QA_WINE_WINDOWS_PE=pass",flush=True)
    assert run(["getenforce"]).strip()=="Enforcing"
    assert run(["systemctl","is-active","firewalld"]).strip()=="active"
    print("QA_WINE_USER_FLATPAK=pass",flush=True)

if __name__=="__main__":
    main()
