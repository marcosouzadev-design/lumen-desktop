#!/usr/bin/env python3
"""QA-only experiment on the disposable R3 installed guest, not a product fix."""
import hashlib
import os
import pathlib
import stat
import subprocess

def run(*args):
    return subprocess.check_output(args, text=True, timeout=30).strip()

def options(mountpoint, field="VFS-OPTIONS"):
    return set(run("findmnt", "-n", "-M", mountpoint, "-o", field).split(","))

def security():
    assert "ro" in options("/")
    assert "ro" in options("/boot")
    assert "SecureBoot enabled" in run("mokutil", "--sb-state").splitlines()
    assert run("getenforce") == "Enforcing"
    assert run("systemctl", "is-active", "firewalld") == "active"

def grubenv():
    values = {}
    for line in run("grub2-editenv", "/boot/grub2/grubenv", "list").splitlines():
        key, sep, value = line.partition("=")
        assert sep and key not in values
        values[key] = value
    return values

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    # This program must never be invoked from a physical or live installation.
    assert os.geteuid() == 0
    assert pathlib.Path("/etc/lumen-qa/session-fixture-ready").is_file()
    assert pathlib.Path("/etc/lumen-qa/grub-namespace-trial").is_file()
    assert "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split()
    assert run("systemd-detect-virt") == "kvm"
    assert run("lsblk", "-dno", "SERIAL", "/dev/vda") == "LUMENQA018"
    assert run("systemctl", "is-active", "graphical.target") == "active"
    assert run("pgrep", "-u", "lumenqa", "-x", "plasmashell")
    security()
    print("QA_GRUB_BOOT_MOUNT_VFS=" + ",".join(sorted(options("/boot"))), flush=True)
    print("QA_GRUB_BOOT_MOUNT_FS=" + ",".join(sorted(options("/boot", "FS-OPTIONS"))), flush=True)
    # Only the VFS mount may be made writable. Never remount a read-only
    # filesystem superblock or globally change the mount flags.
    assert "rw" in options("/boot", "FS-OPTIONS"), "Physical filesystem is read-only; refuse trial"
    env = pathlib.Path("/boot/grub2/grubenv")
    assert env.is_file() and not env.is_symlink()
    metadata = env.stat()
    assert (metadata.st_uid, metadata.st_gid, stat.S_IMODE(metadata.st_mode), metadata.st_size) == (0, 0, 0o600, 1024)
    cfg = pathlib.Path("/boot/grub2/grub.cfg")
    assert cfg.is_file()
    cfg_before = digest(cfg)
    refs = [line.strip() for line in cfg.read_text(errors="replace").splitlines()
            if "boot_success" in line or "boot_indeterminate" in line]
    print("QA_GRUB_CONFIG_BOOTFLAG_REFERENCES=" + str(len(refs)), flush=True)
    before = grubenv()
    print("QA_GRUB_BOOT_SUCCESS_BEFORE=" + before.get("boot_success", "unset"), flush=True)
    child = r"""set -euo pipefail
test "$(readlink /proc/self/ns/mnt)" != "$(readlink /proc/1/ns/mnt)"
mount --bind /boot /boot
mount -o remount,bind,rw /boot
findmnt -n -M /boot -o VFS-OPTIONS | tr ',' '\n' | grep -Fx rw
findmnt -N 1 -n -M /boot -o VFS-OPTIONS | tr ',' '\n' | grep -Fx ro
/usr/sbin/grub2-set-bootflag boot_success
"""
    # Namespace disappears when the child exits; the single intentional
    # persistent write is the real GRUB success flag on this virtual disk.
    try:
        subprocess.run(["unshare", "--mount", "--propagation", "private",
                        "--", "/bin/bash", "-c", child], check=True, timeout=45)
    finally:
        security()
    after = grubenv()
    assert after.get("boot_success") == "1", "Boot-success flag not set"
    assert {k:v for k,v in before.items() if k != "boot_success"} == {
        k:v for k,v in after.items() if k != "boot_success"}, "Unexpected grubenv change"
    metadata = env.stat()
    assert (metadata.st_uid, metadata.st_gid, stat.S_IMODE(metadata.st_mode), metadata.st_size) == (0, 0, 0o600, 1024)
    assert digest(cfg) == cfg_before
    print("QA_GRUB_BOOT_SUCCESS_AFTER=1", flush=True)
    print("QA_GRUB_BOOT_SUCCESS_TRANSITION=" + ("changed" if before.get("boot_success") != "1" else "already-set-idempotent"), flush=True)
    print("QA_GRUB_NAMESPACE_PARENT_RO=pass", flush=True)
    print("QA_GRUB_NAMESPACE_TRIAL=pass; QA-only, not a shipped service correction", flush=True)

if __name__ == "__main__":
    main()
