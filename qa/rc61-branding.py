#!/usr/bin/env python3
"""Display branding only. Run inside the new image build, not on the host."""
import os, pathlib, re, shutil, tempfile
root=pathlib.Path("/")
p=root/"usr/lib/os-release"
assert p.is_file() and not p.is_symlink()
original=p.read_text()
assert re.search(r'^ID=(?:"fedora"|fedora)$',original,re.M)
values={"NAME":'"Lumen Desktop"',"PRETTY_NAME":'"Lumen Desktop RC6.1 (base Fedora Kinoite)"',"LOGO":"lumen-desktop"}
def rewrite(path):
    old=path.read_text()
    assert re.search(r'^ID=(?:"fedora"|fedora)$',old,re.M)
    for key,value in values.items():
        pattern=r"^"+key+r"=.*$"
        assert len(re.findall(pattern,old,re.M))==1,key
        old=re.sub(pattern,lambda _:key+"="+value,old,flags=re.M)
    st=path.stat()
    fd,tmp=tempfile.mkstemp(prefix=".lumen-os-release-",dir=path.parent)
    with os.fdopen(fd,"w") as f:f.write(old)
    os.chmod(tmp,st.st_mode&0o777)
    os.chown(tmp,st.st_uid,st.st_gid)
    os.replace(tmp,path)
rewrite(p)
etc=root/"etc/os-release"
if etc.is_symlink():
    assert etc.resolve()==p
elif etc.exists():
    rewrite(etc)
else:
    etc.symlink_to("../usr/lib/os-release")
icon=root/"usr/share/icons/hicolor/scalable/apps/lumen-desktop.svg"
icon.parent.mkdir(parents=True,exist_ok=True)
shutil.copyfile(root/"usr/share/lumen/branding/lumen-mark.svg",icon)
icon.chmod(0o644)
# Replace only Plymouth watermark assets; leave plugin, animation and password UI intact.
png=root/"usr/share/lumen/branding/lumen-watermark.png"
assert png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
count=0
for theme in ("spinner","bgrt"):
    target=root/f"usr/share/plymouth/themes/{theme}/watermark.png"
    if target.is_file() or target.is_symlink():
        target.unlink()
        shutil.copyfile(png,target)
        target.chmod(0o644)
        count+=1
assert count>=1,"No expected Plymouth watermark assets found"
print("LUMEN_DISPLAY_BRANDING=pass; boot splash runtime pending")
