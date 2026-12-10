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

def liveinst_paths(root):
    """Resolve aliases inside the Live tree; retain distinct hardlink names."""
    root=root.resolve(strict=True)
    resolved={}
    for name in ("usr/bin/liveinst","usr/sbin/liveinst"):
        candidate=root/name
        if not candidate.exists() and not candidate.is_symlink():
            continue
        canonical=candidate.resolve(strict=True)
        assert canonical.is_relative_to(root/"usr"), ("path escapes Live usr",name,canonical)
        assert canonical.is_file() and not canonical.is_symlink()
        assert canonical.stat().st_mode & 0o111, ("not executable",name)
        print("GUI_LIVEINST_PATH",name,str(canonical.relative_to(root)),
              canonical.stat().st_dev,canonical.stat().st_ino,flush=True)
        resolved[canonical]=canonical
    paths=sorted(resolved)
    assert paths,"liveinst not found"
    assert len({x.read_bytes() for x in paths})==1,"divergent liveinst executables; inspect before patching"
    return paths

def apply(root):
    # Host-side only: an extracted disposable Live tree, never host /.
    assert os.geteuid()==0
    root=root.resolve(strict=True)
    assert root!=pathlib.Path("/") and root.name=="root"
    assert (root/"usr/lib/systemd/systemd").is_file()
    assert (root/"usr/share/lumen-installer/patched-modules.sha256").is_file()
    assert (root/"usr/libexec/anaconda/webui-desktop").is_file()
    assert (root/"usr/share/cockpit/anaconda-webui").is_dir()
    validate_ks(root/KS.lstrip("/"))
    launcher=root/"usr/bin/lumen-install"
    candidates=liveinst_paths(root)
    changes={launcher:launcher_source(launcher.read_text())}
    for liveinst in candidates:
        changes[liveinst]=liveinst_source(liveinst.read_text())
    for path,source in changes.items():
        assert path.is_file() and not path.is_symlink()
        assert path.resolve().is_relative_to(root/"usr")
        subprocess.run(["bash","-n"],input=source,text=True,check=True)
    # Detach any hardlink to the protected OCI/OSTree store before mutation.
    # Preserve original ownership, mode, timestamps and SELinux xattrs.
    for path,source in changes.items():
        old=path.stat()
        attrs={k:os.getxattr(path,k) for k in os.listxattr(path)}
        assert "security.selinux" in attrs,path
        tmp=path.with_name("."+path.name+".lumen-qa-new")
        assert not tmp.exists()
        subprocess.run(["cp","-a","--",str(path),str(tmp)],check=True)
        tmp.write_text(source)
        os.utime(tmp,ns=(old.st_atime_ns,old.st_mtime_ns))
        assert tmp.stat().st_uid==old.st_uid and tmp.stat().st_gid==old.st_gid
        assert tmp.stat().st_mode==old.st_mode
        assert {k:os.getxattr(tmp,k) for k in os.listxattr(tmp)}==attrs
        os.replace(tmp,path)
        print("GUI_OFFLINE_PATCH",path.relative_to(root),attrs["security.selinux"],flush=True)
    for path in liveinst_paths(root):
        assert path.read_text()==changes[path]
        assert not re.search(r'\bsetenforce\s+(?:0|Permissive)\b',path.read_text())
    print("GUI_OFFLINE_LAUNCHER_TRIAL=applied",flush=True)

if __name__=="__main__":
    assert len(sys.argv)==2
    apply(pathlib.Path(sys.argv[1]))
