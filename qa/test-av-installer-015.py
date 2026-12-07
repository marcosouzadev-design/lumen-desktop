#!/usr/bin/env python3
"""Real ClamAV engine test with harmless synthetic signatures; read-only installer checks."""
import hashlib, os, pathlib, shlex, subprocess, tempfile
def run(args, env=None, timeout=45):
    p=subprocess.run(args,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
    print("RC",p.returncode,shlex.join(args),p.stdout[-2500:],flush=True)
    return p
def require(condition,label):
    if not condition:
        raise AssertionError(label)
    print("PASS",label,flush=True)
with tempfile.TemporaryDirectory(prefix="lumen-av-qa-") as d:
    root=pathlib.Path(d)
    good=root/"clean.exe"
    hit=root/"synthetic.exe"
    good.write_bytes(b"Lumen QA harmless plain text fixture, expected clean, not a program.\n")
    hit.write_bytes(b"Lumen QA harmless plain text fixture, synthetic signature match only.\n")
    db=root/"qa.hdb"
    data=hit.read_bytes()
    db.write_text(hashlib.md5(data).hexdigest()+":"+str(len(data))+":Lumen.QA.Harmless.Fixture\n")
    # Real engine and real installed Lumen wrapper. Override database only in the
    # temporary test PATH; no installed file or official signature store changes.
    bin=root/"bin"
    bin.mkdir()
    marker=root/"events"
    def stub(name,body):
        p=bin/name
        p.write_text("#!/bin/sh\n"+body+"\n")
        p.chmod(0o755)
    stub("clamscan",'exec /usr/bin/clamscan --database="$QA_DATABASE" "$@"')
    stub("kdialog",'printf "%s\\n" "$1" >> "$QA_EVENTS"; exit 0')
    stub("flatpak",'echo forbidden-flatpak >> "$QA_EVENTS"; exit 97')
    stub("lumen-apps",'echo forbidden-apps >> "$QA_EVENTS"; exit 97')
    env=dict(os.environ,PATH=str(bin)+":"+os.environ["PATH"],QA_DATABASE=str(db),QA_EVENTS=str(marker))
    for file,rc in ((good,0),(hit,1)):
        result=run(["/usr/bin/lumen-scan",str(file)],env)
        require(result.returncode==rc,"real scanner returns "+str(rc))
        if rc==1:
            require("Lumen.QA.Harmless.Fixture" in result.stdout,"real synthetic signature match")
    result=run(["/usr/bin/lumen-compat",str(hit)],env)
    require(result.returncode==1 and marker.read_text().splitlines()==["--error"],"real positive detection blocks compatibility dispatch")
    marker.unlink()
    env["QA_DATABASE"]=str(root/"missing.hdb")
    result=run(["/usr/bin/lumen-scan",str(good)],env)
    require(result.returncode==2,"real scanner fails closed when database is unavailable")
    result=run(["/usr/bin/lumen-compat",str(good)],env)
    require(result.returncode==1 and marker.read_text().splitlines()==["--error"],"real database failure blocks compatibility dispatch")
    # Report production signature availability separately; never equate the QA
    # fixture database with a real production antivirus signature set.
    actual=run(["/usr/bin/lumen-scan",str(good)])
    if actual.returncode==0:
        print("PRODUCTION_DB=available",flush=True)
    elif actual.returncode==2 and any(s in actual.stdout.lower() for s in ("no supported database","no database","database directory","database files","database load")):
        print("PRODUCTION_DB=missing-fail-closed",flush=True)
    else:
        raise AssertionError("unexpected production scan status")
installer=pathlib.Path("/usr/bin/lumen-install")
require(installer.is_file() and os.access(installer,os.X_OK),"installer executable")
require(run(["bash","-n",str(installer)]).returncode==0,"installer shell syntax")
script=installer.read_text()
require("rd.live.image" in script and "kdialog --warningyesno" in script,"installer Live guard and user confirmation")
require("sudo anaconda" in script and "--webui" in script,"installer uses Anaconda web UI")
ks=pathlib.Path("/usr/share/anaconda/interactive-defaults.ks")
require(ks.is_file(),"embedded interactive kickstart")
directives=[l.strip() for l in ks.read_text().splitlines() if l.strip() and not l.lstrip().startswith("#")]
require(len(directives)==1 and directives[0].startswith("bootc "),"kickstart contains only bootc payload directive")
require("containers-storage:localhost/lumen-desktop:0.1" in directives[0],"kickstart references intended local payload")
require(pathlib.Path("/usr/bin/anaconda").exists() or pathlib.Path("/usr/sbin/anaconda").exists(),"Anaconda binary exists")
run(["lsblk","-o","NAME,TYPE,SIZE,RO,MODEL"])
print("APPS_SAFE_TESTS=pass",flush=True)
