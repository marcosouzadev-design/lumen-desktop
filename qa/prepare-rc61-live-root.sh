#!/bin/bash
# Run only in a disposable, extracted Live root. Never alter installed payload stores.
set -euo pipefail
[[ $# == 1 ]]
root=$(realpath "$1")
[[ "$root" != / && -f "$root/usr/lib/systemd/systemd" && -f "$root/etc/selinux/targeted/contexts/files/file_contexts" ]]
for dir in etc var usr; do
    test -d "$root/$dir" && test ! -L "$root/$dir"
done
# Review all packaged update-conditioned system services before writing global stamps.
# Unknown work must be reviewed rather than silently skipped.
python3 - "$root" <<'PY'
import pathlib,sys,re
root=pathlib.Path(sys.argv[1])
known={"ldconfig.service","systemd-update-done.service","systemd-hwdb-update.service","systemd-sysusers.service","systemd-journal-catalog-update.service"}
for base in ("usr/lib/systemd/system","etc/systemd/system"):
    for p in (root/base).rglob("*"):
        if p.is_symlink() or not p.is_file() or p.suffix not in (".service",".conf",".timer",".target"):
            continue
        text=p.read_text(errors="replace")
        if re.search(r"^\s*ConditionNeedsUpdate\s*=",text,re.M):
            name=p.parent.name.removesuffix(".d") if p.suffix==".conf" else p.name
            print("RC61_UPDATE_CONDITION",str(p.relative_to(root)))
            assert name in known, "Review additional offline maintenance: "+name
PY
# R2: systemd offline tools require a working procfs for path/fd resolution.
# Create a fresh PID/mount/network namespace; never bind host /proc, /sys or /dev.
# Mount propagation is private and the proc mount disappears with the namespace.
test -d "$root/proc" && test ! -L "$root/proc"
if mountpoint -q "$root/proc"; then echo "Unexpected existing proc mount" >&2; exit 1; fi
uname -r
unshare --mount --pid --fork --net --propagation private --mount-proc="$root/proc" chroot "$root" /usr/bin/bash -euc '
    test -r /proc/self/mountinfo
    test -d /proc/self/fd
    echo RC61_OFFLINE_PROC=pass
    systemd-hwdb --version
    # ldconfig -X preserves library symlinks. Only offline maintenance on this image.
    export LC_ALL=C.UTF-8
    locale -a | grep -Eix "pt_BR\.(utf8|utf-8)"
    # Package-installed definitions may require these standard offline caches.
    if test -f /usr/lib/systemd/system/systemd-sysusers.service; then systemd-sysusers; fi
    if test -f /usr/lib/systemd/system/systemd-hwdb-update.service; then
        systemd-hwdb update
        test -s /etc/udev/hwdb.bin
        stat -c "RC61_HWDB_BYTES=%s" /etc/udev/hwdb.bin
    fi
    if test -f /usr/lib/systemd/system/systemd-journal-catalog-update.service; then journalctl --update-catalog; fi
    ldconfig -X
    test -s /etc/ld.so.cache
    ldconfig -p > /tmp/lumen-ld-cache-readback
    grep -q "libc.so.6" /tmp/lumen-ld-cache-readback
    grep -q "libQt6Core.so.6" /tmp/lumen-ld-cache-readback
    rm /tmp/lumen-ld-cache-readback
'
if mountpoint -q "$root/proc"; then echo "Unexpected leaked proc mount" >&2; exit 1; fi
# In the Live filesystem only, implement Fedora Live compose marker fix.
# Preserve normal vendor conditions, including rebuilding for absent cache or future /usr changes.
python3 - "$root" <<'PY'
import os,pathlib,sys
root=pathlib.Path(sys.argv[1])
usr=root/"usr"
for name in ("etc/.updated","var/.updated"):
    p=root/name
    assert not p.is_symlink()
    if p.exists():
        assert p.is_file() and p.stat().st_nlink==1
    p.write_text("# Offline maintenance completed during Lumen Live composition.\n")
    p.chmod(0o644)
    os.utime(p,ns=(usr.stat().st_mtime_ns,usr.stat().st_mtime_ns))
    print(name,p.stat().st_mtime_ns)
# osbuild may drop /etc/locale.conf from the Live root; restore image default only.
p=root/"etc/locale.conf"
assert not p.is_symlink() and (not p.exists() or p.stat().st_nlink==1)
p.write_text("LANG=pt_BR.UTF-8\n")
p.chmod(0o644)
PY
echo RC61_LIVE_OFFLINE_MAINTENANCE=pass
