#!/usr/bin/env python3
"""Refresh existing Live maintenance stamps after all /usr tree mutations."""
import os
import pathlib
import stat
import sys
import tempfile

NSEC = 1_000_000_000

def refresh(root):
    root = pathlib.Path(root).resolve(strict=True)
    if root == pathlib.Path("/"):
        raise ValueError("Refusing host root")
    for name in ("usr", "etc", "var"):
        p = root / name
        if not stat.S_ISDIR(p.lstat().st_mode):
            raise ValueError(f"Not a real directory: {p}")
    stamps = [root / name / ".updated" for name in ("etc", "var")]
    for p in stamps:
        st = p.lstat()
        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
            raise ValueError(f"Unsafe Live stamp: {p}")
    # SquashFS stores mtime with one-second precision. Match the packed /usr.
    usr_ns = (root / "usr").stat().st_mtime_ns
    packed_ns = usr_ns // NSEC * NSEC
    for p in stamps:
        before = p.stat()
        attrs = {key: os.getxattr(p, key) for key in os.listxattr(p)}
        # In-place write preserves the SELinux label and other xattrs.
        p.write_text("# Offline maintenance completed during Lumen Live composition.\n"
                     f"TIMESTAMP_NSEC={packed_ns}\n", encoding="utf-8")
        os.utime(p, ns=(packed_ns, packed_ns))
        after = p.stat()
        assert (before.st_ino, before.st_mode, before.st_uid, before.st_gid) == (
            after.st_ino, after.st_mode, after.st_uid, after.st_gid), p
        assert attrs == {key: os.getxattr(p, key) for key in os.listxattr(p)}, p
        assert after.st_mtime_ns == packed_ns, p
        print(f"RC61_FINAL_STAMP {p.relative_to(root)}={after.st_mtime_ns} usr={usr_ns}")
    assert (root / "usr").stat().st_mtime_ns == usr_ns

def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        for name in ("usr", "etc", "var"):
            (root / name).mkdir()
        for name in ("etc", "var"):
            p = root / name / ".updated"
            p.write_text("old\n")
            os.setxattr(p, "user.lumen-test", b"preserve")
            os.utime(p, ns=(NSEC, NSEC))
        # Simulate a later detach of an immediate /usr child.
        (root / "usr" / "local").symlink_to("elsewhere")
        ns = 1_797_100_000_123_456_789
        os.utime(root / "usr", ns=(ns, ns))
        refresh(root)
        expected = ns // NSEC * NSEC
        for name in ("etc", "var"):
            p = root / name / ".updated"
            assert p.stat().st_mtime_ns == expected
            assert f"TIMESTAMP_NSEC={expected}\n" in p.read_text()
            assert os.getxattr(p, "user.lumen-test") == b"preserve"
        p = root / "var" / ".updated"
        p.unlink()
        os.link(root / "etc" / ".updated", p)
        try:
            refresh(root)
        except ValueError:
            pass
        else:
            raise AssertionError("Hardlinked marker was accepted")
        assert p.stat().st_nlink == 2
    print("RC61_STAMP_REGRESSION=pass")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: refresh-rc61-live-stamps.py ROOT|--self-test")
    if sys.argv[1] == "--self-test":
        self_test()
    else:
        refresh(sys.argv[1])
