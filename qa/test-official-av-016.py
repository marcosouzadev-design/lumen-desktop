#!/usr/bin/env python3
"""Obtain official ClamAV signatures as a non-root Live user; no system writes."""
import os, pathlib, subprocess, tempfile, re
def run(args, env=None, timeout=60):
    r=subprocess.run(args,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
    print("RC",r.returncode,args,r.stdout[-12000:],flush=True)
    return r
def require(condition,label):
    if not condition: raise AssertionError(label)
    print("PASS",label,flush=True)
require(os.getuid()!=0,"unprivileged Live QA user")
with tempfile.TemporaryDirectory(prefix="lumen-official-av-") as td:
    root=pathlib.Path(td)
    db=root/"db"; db.mkdir()
    config=root/"freshclam.conf"
    config.write_text("\n".join([
        "DatabaseDirectory "+str(db),
        "DatabaseMirror database.clamav.net",
        "DNSDatabaseInfo current.cvd.clamav.net",
        "TestDatabases yes",
        "MaxAttempts 1",
        "ConnectTimeout 20",
        "ReceiveTimeout 60",
        "DatabaseOwner "+os.environ["USER"],
        "LogTime yes",
    ])+"\n")
    # Do not use curl, third party mirrors, or retry loops to bypass CDN controls.
    fresh=run(["freshclam","--config-file="+str(config),"--stdout"],timeout=300)
    require(fresh.returncode==0,"official freshclam bootstrap")
    for name in ("main","daily","bytecode"):
        candidates=[db/(name+".cvd"),db/(name+".cld")]
        files=[p for p in candidates if p.is_file() and p.stat().st_size>0]
        require(len(files)==1,"official "+name+" database exists")
        # FreshClam's initial full download should be signed CVD, not local CLD.
        require(files[0].suffix==".cvd","initial official signed CVD "+name)
        info=run(["sigtool","--info",str(files[0])],timeout=45)
        require(info.returncode==0 and re.search(r"Verification\s+OK",info.stdout,re.I),"signature verified "+name)
    version=run(["clamscan","--database="+str(db),"--version"])
    require(version.returncode==0,"ClamAV official database version")
    clean=root/"clean.exe"; clean.write_text("Lumen QA harmless text, not executable.\n")
    # EICAR standard non-malicious antivirus test pattern, generated only in the guest.
    eicar=root/"eicar.exe"
    eicar.write_bytes(b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$"+b"EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*")
    require(eicar.stat().st_size==68,"standard EICAR fixture length")
    bin=root/"bin"; bin.mkdir(); marker=root/"events"
    def stub(name,body):
        p=bin/name; p.write_text("#!/bin/sh\n"+body+"\n"); p.chmod(0o755)
    stub("clamscan",'exec /usr/bin/clamscan --database="$QA_DB" "$@"')
    stub("kdialog",'printf "%s\\n" "$1" >> "$QA_MARKER"; exit 0')
    stub("flatpak",'echo forbidden-flatpak >> "$QA_MARKER"; exit 97')
    stub("lumen-apps",'echo forbidden-apps >> "$QA_MARKER"; exit 97')
    env=dict(os.environ,PATH=str(bin)+":"+os.environ["PATH"],QA_DB=str(db),QA_MARKER=str(marker))
    require(run(["/usr/bin/lumen-scan",str(clean)],env,timeout=90).returncode==0,"official DB clean fixture")
    hit=run(["/usr/bin/lumen-scan",str(eicar)],env,timeout=90)
    require(hit.returncode==1 and "Eicar" in hit.stdout.title(),"official DB EICAR detection")
    blocked=run(["/usr/bin/lumen-compat",str(eicar)],env,timeout=90)
    require(blocked.returncode==1 and marker.read_text().splitlines()==["--error"],"compat blocks real official detection")
    print("OFFICIAL_AV=pass",flush=True)
print("APPS_SAFE_TESTS=pass",flush=True)
