#!/usr/bin/env python3
"""Detach only Live hardlinks with conflicting SELinux policy contexts.

Run in Fedora with the extracted Live root mounted at /tree. Never traverse
the protected OSTree/OCI stores. Preserve file data, mode, owner and xattrs.
"""
import ctypes as c
import errno, os, pathlib, stat, subprocess, tempfile
root=pathlib.Path("/tree")
assert root.is_dir() and (root/"usr/lib/systemd/systemd").is_file()
protected={root/"sysroot/ostree",root/"var/lib/containers/storage"}
lib=c.CDLL("libselinux.so.1",use_errno=True)
class Opt(c.Structure):
    _fields_=[("type",c.c_int),("value",c.c_char_p)]
lib.selabel_open.argtypes=[c.c_uint,c.POINTER(Opt),c.c_uint]
lib.selabel_open.restype=c.c_void_p
lib.selabel_lookup_raw.argtypes=[c.c_void_p,c.POINTER(c.c_char_p),c.c_char_p,c.c_int]
lib.selabel_lookup_raw.restype=c.c_int
lib.freecon.argtypes=[c.c_char_p]
lib.selabel_close.argtypes=[c.c_void_p]
opts=(Opt*1)(Opt(3,b"/tree/etc/selinux/targeted/contexts/files/file_contexts"))
handle=lib.selabel_open(0,opts,1)
if not handle: raise OSError(c.get_errno(),"selabel_open")
def context(p,mode):
    dest=c.c_char_p()
    if lib.selabel_lookup_raw(handle,c.byref(dest),os.fsencode("/"+str(p.relative_to(root))),stat.S_IFMT(mode)):
        err=c.get_errno()
        if err==errno.ENOENT: return None
        raise OSError(err,str(p))
    try: return dest.value
    finally: lib.freecon(dest)
def xattrs(p):
    return {k:os.getxattr(p,k,follow_symlinks=False) for k in os.listxattr(p,follow_symlinks=False)}
groups={}
dev=root.stat().st_dev
def walk_error(error): raise error
for directory,dirs,files in os.walk(root,followlinks=False,onerror=walk_error):
    d=pathlib.Path(directory)
    for name in dirs[:]:
        p=d/name
        if p in protected: dirs.remove(name); continue
        st=p.lstat()
        if stat.S_ISLNK(st.st_mode): dirs.remove(name); files.append(name)
        elif st.st_dev!=dev: raise RuntimeError("Unexpected mount: "+str(p))
    for name in files:
        p=d/name
        if p in protected: continue
        st=p.lstat()
        if st.st_dev!=dev: raise RuntimeError("Unexpected mount: "+str(p))
        if st.st_nlink>1:
            groups.setdefault((st.st_dev,st.st_ino),[]).append((p,st))
count=0
for paths in groups.values():
    first,st=paths[0]
    old=xattrs(first).get("security.selinux",b"").rstrip(b"\x00")
    labels={}
    for p,ps in paths:
        want=context(p,ps.st_mode)
        # No rule means setfiles leaves the original label unchanged.
        labels.setdefault(want if want is not None else old,[]).append((p,ps))
    external=st.st_nlink>len(paths)
    keep=old if external else (old if old in labels else max(labels,key=lambda k:len(labels[k])))
    for label,entries in labels.items():
        if label==keep: continue
        for p,ps in entries:
            if not (stat.S_ISREG(ps.st_mode) or stat.S_ISLNK(ps.st_mode)):
                raise RuntimeError("Unsupported conflicting hardlink: "+str(p))
            attrs=xattrs(p)
            with tempfile.TemporaryDirectory(prefix=".lumen-detach-",dir=p.parent) as tmp:
                copy=pathlib.Path(tmp)/"entry"
                subprocess.run(["cp","-a","--reflink=auto","--",str(p),str(copy)],check=True)
                cs=copy.lstat()
                assert (cs.st_mode,cs.st_uid,cs.st_gid,cs.st_size,cs.st_mtime_ns)==(ps.st_mode,ps.st_uid,ps.st_gid,ps.st_size,ps.st_mtime_ns),str(p)
                assert xattrs(copy)==attrs,str(p)
                if stat.S_ISLNK(ps.st_mode): assert os.readlink(p)==os.readlink(copy)
                else: subprocess.run(["cmp","--",str(p),str(copy)],check=True)
                os.replace(copy,p)
            count+=1
            if count<=20 or p.name in ("systemd","bash"): print("Detached",p,"expected",label,flush=True)
lib.selabel_close(handle)
print("DETACHED_CONFLICTING_LIVE_PATHS="+str(count),flush=True)
