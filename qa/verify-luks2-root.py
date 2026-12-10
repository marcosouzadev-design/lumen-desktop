#!/usr/bin/env python3
"""QA-only: require the mounted Btrfs root to actually be backed by LUKS2."""
import pathlib, re, subprocess

def run(*args):
    return subprocess.check_output(args, text=True).strip()

assert "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split()
assert run("findmnt", "-n", "-o", "FSTYPE", "/sysroot") == "btrfs"
source = run("findmnt", "-n", "-o", "SOURCE", "/sysroot").split("[", 1)[0]
assert source.startswith("/dev/"), source
rows = [line.split() for line in run("lsblk", "--inverse", "--noheadings", "--raw",
                                    "--output", "TYPE,PATH,FSTYPE", source).splitlines()]
print("QA_LUKS_ROOT_ANCESTRY", rows, flush=True)
assert any(row[0] == "crypt" for row in rows), rows
containers = [row[1] for row in rows if len(row) == 3 and row[2] == "crypto_LUKS"]
assert len(containers) == 1, containers
assert containers[0].startswith("/dev/vda"), containers
uuid = run("cryptsetup", "luksUUID", containers[0])
assert re.fullmatch(r"[0-9a-f-]{36}", uuid), uuid
print("QA_LUKS_CONTAINER_UUID=" + uuid, flush=True)
header = run("cryptsetup", "luksDump", containers[0])
assert re.search(r"^Version:\s+2\s*$", header, re.M), "LUKS2 header not found"
assert re.search(r"(?:^|\s)rd\.luks\.uuid=", pathlib.Path("/proc/cmdline").read_text()), "No LUKS boot argument"
assert pathlib.Path("/etc/crypttab").is_file()
assert any(line.strip() and not line.lstrip().startswith("#") for line in pathlib.Path("/etc/crypttab").read_text().splitlines())
print("QA_LUKS2_ROOT=pass", flush=True)
