#!/usr/bin/env python3
"""Exact Live-only launcher correction. Never relax SELinux, never enable remote WebUI."""
import os, pathlib, re, shutil, subprocess, sys

KS="/usr/share/anaconda/interactive-defaults.ks"
OLD="exec sudo anaconda --kickstart="+KS+" --webui"
NEW="exec liveinst --kickstart="+KS

def launcher_source(source):
    assert source.count(OLD)==1, "unexpected Lumen launcher"
    assert "rd.live.image" in source and "kdialog --warningyesno" in source
    return source.replace(OLD,NEW,1)

def liveinst_source(source):
    # Upstream liveinst handles pkexec, graphical-session environment and the
    # early local browser. Its generic kickstart warning is inappropriate for
    # the Lumen payload-only defaults file; do not allow any other KS path.
    assert 'anaconda --liveinst --graphical' in source
    assert '/usr/libexec/anaconda/webui-desktop -t live' in source
    assert 'pkexec "$0" "$@"' in source
    old='    /usr/sbin/setenforce 0'
    assert source.count(old)==1, "unexpected SELinux transition; review upstream"
    source=source.replace(old,'    test "$current" = Enforcing || exit 1',1)
    end='    /usr/sbin/setenforce "$current"'
    assert source.count(end)==1
    source=source.replace(end,'    test "$(/usr/sbin/getenforce)" = Enforcing || exit 1',1)
    anchor='    ks=*|kickstart=*|--ks=*|--kickstart=*|inst.ks=*|--inst.ks=*|inst.kickstart=*|--inst-kickstart=*)'
    assert source.count(anchor)==1,"unexpected upstream Kickstart handling"
    source=source.replace(anchor,'    --kickstart='+KS+')\n        ;;\n'+anchor,1)
    assert not re.search(r'\bsetenforce\s+(?:0|Permissive)\b',source)
    return source

def validate_ks(path):
    lines=[x.strip() for x in path.read_text().splitlines() if x.strip() and not x.lstrip().startswith("#")]
    assert len(lines)==2 and lines[0].startswith("bootc ") and "containers-storage:localhost/lumen-desktop:0.1" in lines[0] and lines[1]=="xconfig --startxonboot", lines

def apply():
    assert os.geteuid()==0
    assert "rd.live.image" in pathlib.Path("/proc/cmdline").read_text().split()
    assert not pathlib.Path("/run/ostree-booted").exists() or "rd.live.image" in pathlib.Path("/proc/cmdline").read_text().split()
    assert subprocess.check_output(["getenforce"],text=True).strip()=="Enforcing"
    assert pathlib.Path("/usr/libexec/anaconda/webui-desktop").is_file()
    assert pathlib.Path("/usr/share/cockpit/anaconda-webui").is_dir()
    validate_ks(pathlib.Path(KS))
    launcher=pathlib.Path("/usr/bin/lumen-install")
    liveinst=pathlib.Path(shutil.which("liveinst") or "/nonexistent").resolve(strict=True)
    assert liveinst.is_file() and launcher.is_file()
    changes={launcher:launcher_source(launcher.read_text()),liveinst:liveinst_source(liveinst.read_text())}
    for source in changes.values():
        subprocess.run(["bash","-n"],input=source,text=True,check=True)
    for path,source in changes.items():
        path.write_text(source)
        subprocess.run(["restorecon",str(path)],check=True)
    assert subprocess.check_output(["getenforce"],text=True).strip()=="Enforcing"
    print("GUI_LIVE_LAUNCHER_TRIAL=applied",flush=True)

if __name__=="__main__":
    apply()
