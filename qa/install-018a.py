#!/usr/bin/env python3
"""0.1.8-A: destructive installation ONLY inside an isolated disposable QEMU VM."""
import json, pathlib, re, secrets, shlex, shutil, socket, subprocess, sys, tempfile, time

iso, output = sys.argv[1:]
iso = str(pathlib.Path(iso).resolve(strict=True))
out = pathlib.Path(output).resolve()
out.mkdir(parents=True, exist_ok=True)

def qa_boot_media(original):
    """Private test-only derivative: change only GRUB text, never the payload."""
    candidate = out / "PRIVATE-QA-ONLY.iso"
    if candidate.exists():
        raise RuntimeError("Refusing to reuse a QA-only ISO")
    result = subprocess.run(["xorriso", "-indev", original, "-find", "/", "-name",
        "grub.cfg", "-exec", "echo", "--"], text=True, capture_output=True, check=True)
    paths = []
    for line in result.stdout.splitlines():
        fields = shlex.split(line)
        if len(fields) == 1 and fields[0].startswith("/") and fields[0].endswith("/grub.cfg"):
            paths.append(fields[0])
    if not paths:
        raise RuntimeError("No external GRUB configuration discovered; QA ISO not created")
    with tempfile.TemporaryDirectory(prefix="lumen-grub-qa-") as tmp:
        temp = pathlib.Path(tmp)
        maps = []
        changes = []
        for i, path in enumerate(dict.fromkeys(paths)):
            file = temp / (str(i) + ".cfg")
            subprocess.run(["xorriso", "-osirrox", "on", "-indev", original,
                "-extract", path, str(file)], check=True)
            old = file.read_text()
            lines = []
            count = 0
            for line in old.splitlines(keepends=True):
                if re.match(r"^\s*linux(?:efi|16)?\s+", line) and "rd.live.image" in line:
                    if "enforcing=1" not in line or "systemd.debug" in line or line.rstrip().endswith("\\"):
                        raise RuntimeError("Unexpected Live kernel command line; refuse QA change")
                    line = line.rstrip("\r\n") + " systemd.debug_shell=1\n"
                    count += 1
                lines.append(line)
            if count:
                file.write_text("".join(lines))
                maps += ["-map", str(file), path]
                changes.append(f"{path}: {count} Live entries")
        if not maps:
            raise RuntimeError("No Live GRUB kernel entries found")
        subprocess.run(["xorriso", "-indev", original, "-outdev", str(candidate),
            *maps, "-boot_image", "any", "replay", "-commit", "-end"], check=True)
        subprocess.run(["implantisomd5", "--force", str(candidate)], check=True)
        subprocess.run(["checkisomd5", str(candidate)], check=True)
        for name in ("vmlinuz", "initrd.img"):
            for label, image in (("old", original), ("new", str(candidate))):
                subprocess.run(["xorriso", "-osirrox", "on", "-indev", image,
                    "-extract", "/images/pxeboot/" + name, str(temp / (label + "-" + name))], check=True)
            subprocess.run(["cmp", str(temp / ("old-" + name)), str(temp / ("new-" + name))], check=True)
        (out / "qa-boot-media.txt").write_text(
            "PRIVATE QA DERIVATIVE ONLY; original ISO and embedded payload unchanged; "
            "debug console is for isolated installation backend test, not production authorization.\n"
            + "\n".join(changes) + "\n")
    return str(candidate)

disk = out / "target.qcow2"
media = out / "qa-media.img"
if disk.exists() or media.exists():
    raise RuntimeError("Refusing to reuse a QA disk")
subprocess.run(["qemu-img", "create", "-f", "qcow2", str(disk), "40G"], check=True)
with media.open("xb") as f:
    f.truncate(64 * 1024 * 1024)
subprocess.run(["mkfs.vfat", "-n", "LUMENQA", str(media)], check=True)
firmware = pathlib.Path("/usr/share/OVMF")
shutil.copyfile(firmware / "OVMF_VARS_4M.ms.fd", out / "vars.fd")
# Random per-run QA credentials; never print or publish them or the target disk.
password_hash = subprocess.run(["openssl", "passwd", "-6", "-stdin"],
    input=secrets.token_hex(32) + "\n", text=True, capture_output=True, check=True).stdout.strip()

probe = r"""#!/bin/bash
set -u
exec >/dev/ttyS0 2>&1
echo LUMEN_INSTALLED_QA_BEGIN
rc=0
check() {
    if "$@"; then echo "PASS $*"; else echo "FAIL $*"; rc=1; fi
}
cat /etc/os-release
cat /proc/cmdline
findmnt /
lsblk -o NAME,TYPE,SIZE,FSTYPE,MOUNTPOINTS
check test -d /sys/firmware/efi
check bash -c 'mokutil --sb-state | grep -Fx "SecureBoot enabled"'
check bash -c '! grep -qw rd.live.image /proc/cmdline'
check bash -c '! grep -Eq "systemd[.]debug[-_]shell|rd[.]systemd[.]debug[-_]shell" /proc/cmdline'
check bash -c '! systemctl is-active --quiet debug-shell.service'
check bash -c '! systemctl is-enabled --quiet debug-shell.service'
check test -e /run/ostree-booted
check bash -c 'test "$(getenforce)" = Enforcing'
check systemctl is-active firewalld
check systemctl is-active graphical.target
check bootc status
check bash -c 'bootc status --json | python3 -c "import json,sys; assert json.load(sys.stdin)[\"status\"][\"booted\"]"'
check ostree admin status
check bash -c 'test "$(findmnt -n -o FSTYPE /sysroot)" = btrfs || test "$(findmnt -n -o FSTYPE /)" = btrfs'
check test -x /usr/bin/lumen-av
check test -x /usr/bin/lumen-compat
check test -x /usr/bin/lumen-scan
check test ! -e /usr/bin/lumen-install
check test ! -e /etc/systemd/system/bootloader-update.service.d/90-lumen-live.conf
check systemctl is-enabled lumen-av-update.timer
check systemctl is-active lumen-av-update.timer
check runuser -u clamupdate -- test -w /var/lib/clamav
check bash -c 'systemctl show -p User --value lumen-av-update.service | grep -Fx clamupdate'
check bash -c 'systemctl show -p NoNewPrivileges --value lumen-av-update.service | grep -Fx yes'
check bash -c 'systemctl show -p ProtectSystem --value lumen-av-update.service | grep -Fx strict'
check bash -c 'systemctl show -p ExecCondition --value mcelog.service | grep -F -- --is-cpu-supported'
systemctl status bootloader-update.service mcelog.service lumen-av-update.timer --no-pager || true
systemctl --failed --no-pager
check bash -c 'test "$(systemctl --failed --no-legend --plain | wc -l)" -eq 0'
/usr/bin/lumen-av status
avrc=$?
echo AV_OFFLINE_STATUS_RC=$avrc
# No network is available here. Missing signatures are not a detection pass.
if test "$avrc" -ne 0 && test "$avrc" -ne 2; then rc=1; fi
echo LUMEN_INSTALLED_QA_RC=$rc
echo LUMEN_INSTALLED_QA_END
sync
exit "$rc"
"""
ks = """#version=DEVEL
cmdline
lang en_US.UTF-8
keyboard us
timezone UTC --utc
rootpw --lock
user --name=lumenqa --groups=wheel --iscrypted --password=HASH_PLACEHOLDER
ignoredisk --only-use=vda
clearpart --all --initlabel --drives=vda
zerombr
autopart --type=btrfs --noswap
bootloader --boot-drive=vda
selinux --enforcing
firewall --enabled
firstboot --disable
poweroff
%post --erroronfail
set -eu
install -d -m 0755 /etc/lumen-qa /etc/systemd/system/timers.target.wants
cat > /etc/lumen-qa/first-boot.sh <<'QA_PROBE'
""" + probe + """QA_PROBE
chmod 0755 /etc/lumen-qa/first-boot.sh
cat > /etc/systemd/system/lumen-install-qa.service <<'EOF'
[Unit]
Description=Disposable installation QA evidence
[Service]
Type=oneshot
ExecStart=/bin/bash /etc/lumen-qa/first-boot.sh
EOF
cat > /etc/systemd/system/lumen-install-qa.timer <<'EOF'
[Unit]
Description=Disposable first boot QA
[Timer]
OnBootSec=120s
Unit=lumen-install-qa.service
[Install]
WantedBy=timers.target
EOF
ln -s ../lumen-install-qa.timer /etc/systemd/system/timers.target.wants/lumen-install-qa.timer
%end
"""
ks = ks.replace("HASH_PLACEHOLDER", password_hash)
installer = r"""#!/bin/bash
set -Eeuo pipefail
dir=$(cd -- "$(dirname -- "$0")" && pwd)
# Inherited console/USB log from the unprivileged launcher; serial is a separate
# required progress channel before any destructive operation.
trap 'rc=$?; echo "INSTALL_EXIT_RC=$rc"; sync' EXIT
trap 'echo "INSTALL_ERROR_LINE=$LINENO RC=$?"; printf "LUMEN_INSTALL_ERROR\n" > /dev/ttyS0 || true' ERR
echo ROOT_PREFLIGHT_BEGIN
printf 'LUMEN_ROOT_PREFLIGHT_BEGIN\n' > /dev/ttyS0
test "$(id -u)" -eq 0
echo CHECK_LIVE_AND_SECURITY
grep -qw rd.live.image /proc/cmdline
test "$(getenforce)" = Enforcing
mokutil --sb-state | grep -Fx 'SecureBoot enabled'
echo CHECK_TARGET_DISK
lsblk -o NAME,TYPE,SIZE,RO,SERIAL,MODEL
test -b /dev/vda
test "$(lsblk -dn -o SERIAL /dev/vda | xargs)" = LUMENQA018
test "$(blockdev --getsize64 /dev/vda)" -eq 42949672960
test "$(lsblk -nr -o NAME /dev/vda | wc -l)" -eq 1
# Only the blank virtual disk and the attached FAT evidence device may exist.
qa_device=$(readlink -f /dev/disk/by-label/LUMENQA)
test "$qa_device" != /dev/vda
while read -r path kind; do
    if test "$kind" = disk; then
        case "$path" in /dev/zram[0-9]*) continue ;; esac
        test "$path" = /dev/vda || test "$path" = "$qa_device"
    fi
done < <(lsblk -dnpo PATH,TYPE)
lsblk -o NAME,TYPE,SIZE,RO,SERIAL,MODEL
echo CHECK_LOCAL_PAYLOAD
sourceks=/usr/share/anaconda/interactive-defaults.ks
test -f "$sourceks"
mapfile -t directives < <(grep -Ev '^[[:space:]]*(#|$)' "$sourceks")
test "${#directives[@]}" -eq 1
payload=$(grep -E '^bootc ' "$sourceks")
printf '%s\n' "$payload" | grep -F 'containers-storage:localhost/lumen-desktop:0.1'
podman image exists localhost/lumen-desktop:0.1
echo LOCAL_PAYLOAD_PRESENT
umask 077
cp "$dir/QA.KS" /tmp/lumen-install-qa.ks
printf '\n%s\n' "$payload" >> /tmp/lumen-install-qa.ks
# Validate the actual guest parser, not the host Fedora version.
echo CHECK_INSTALLER_LOCALE
# The diagnostic root shell lacks the normal graphical session's locale.
# Export to both the process and the transient guest systemd manager so
# installer modules launched through service activation see the same locale.
if locale -a | grep -Eiq '^en_US[.]utf-?8 > /tmp/lumen-anaconda-help.txt
grep -E -- 'cmdline|kickstart' /tmp/lumen-anaconda-help.txt
if command -v ksvalidator >/dev/null; then
    echo CHECK_KICKSTART
    ksvalidator /tmp/lumen-install-qa.ks
fi
echo LUMEN_INSTALL_START
printf 'LUMEN_INSTALL_START\n' > /dev/ttyS0
sync
# Explicit noninteractive mode. Preserve SELinux and the local payload directive.
# Do not emit the kickstart or password hash into published logs.
anaconda --cmdline --kickstart=/tmp/lumen-install-qa.ks
echo LUMEN_ANACONDA_RETURNED_SUCCESS
printf 'LUMEN_ANACONDA_RETURNED_SUCCESS\n' > /dev/ttyS0
sync
systemctl poweroff
"""
launcher = r"""#!/bin/bash
set -u
dir=$(cd -- "$(dirname -- "$0")" && pwd)
# Record even sudo failures or missing guest commands, before requesting root.
exec > >(tee "$dir/INSTALL.LOG") 2>&1
echo LUMEN_AUTH_PROBE_BEGIN
id
path=$(command -v anaconda)
echo "ANACONDA_PATH=$path"
sudo -n -l "$path" --kickstart=/usr/share/anaconda/interactive-defaults.ks --webui
echo "LUMEN_INTERACTIVE_SUDO_LIST_RC=$?"
# Read-only authorization probe. Do not launch installation from this session.
sync
echo LUMEN_AUTH_PROBE_END
sync
"""
root_launcher = r"""#!/bin/bash
set -Eeuo pipefail
dir=$(cd -- "$(dirname -- "$0")" && pwd)
exec > >(tee -a "$dir/INSTALL.LOG") 2>&1
test "$(id -u)" -eq 0
grep -qw rd.live.image /proc/cmdline
grep -qw systemd.debug_shell=1 /proc/cmdline
echo LUMEN_QA_ONLY_ROOT_CONSOLE
bash "$dir/INSTALL.SH"
"""
# No host block device, network, shared folders, or arbitrary user-supplied disk is passed to QEMU.
for name, data in [("QA.KS", ks), ("INSTALL.SH", installer), ("LAUNCH.SH", launcher), ("ROOT.SH", root_launcher)]:
    tmp = out / name
    tmp.write_text(data)
    subprocess.run(["mcopy", "-i", str(media), str(tmp), "::" + name], check=True)
    tmp.unlink()

class VM:
    def __init__(self, phase, live):
        self.phase = phase
        self.path = "/tmp/lumen-install-" + secrets.token_hex(6) + ".sock"
        self.log = (out / (phase + "-qemu.log")).open("w")
        self.serial = out / (phase + "-serial.log")
        args = ["qemu-system-x86_64", "-machine", "q35,smm=on", "-accel", "kvm",
            "-cpu", "host", "-smp", "4", "-m", "6144", "-nic", "none",
            "-display", "none", "-device", "virtio-vga", "-no-reboot",
            "-serial", "file:" + str(self.serial), "-qmp", "unix:" + self.path + ",server=on,wait=off",
            "-drive", "if=pflash,format=raw,readonly=on,file=" + str(firmware / "OVMF_CODE_4M.secboot.fd"),
            "-drive", "if=pflash,format=raw,file=" + str(out / "vars.fd"),
            "-global", "driver=cfi.pflash01,property=secure,value=on",
            "-drive", "if=none,id=target,format=qcow2,file=" + str(disk),
            "-device", "virtio-blk-pci,drive=target,serial=LUMENQA018"]
        if live:
            args += ["-cdrom", iso, "-boot", "order=d,strict=on",
                "-device", "qemu-xhci,id=qa_usb",
                "-drive", "if=none,id=qa_media,format=raw,file=" + str(media) + ",cache=writethrough"]
        else:
            args += ["-boot", "order=c,strict=on"]
        (out / (phase + "-command.txt")).write_text(" ".join(args) + "\n")
        self.p = subprocess.Popen(args, stdout=self.log, stderr=subprocess.STDOUT)
        self.s = socket.socket(socket.AF_UNIX)
        for _ in range(150):
            if self.p.poll() is not None:
                raise RuntimeError("QEMU failed to start")
            try:
                self.s.connect(self.path)
                break
            except (FileNotFoundError, ConnectionRefusedError):
                time.sleep(.2)
        else:
            raise RuntimeError("QMP unavailable")
        self.s.settimeout(30)
        self.f = self.s.makefile("rwb")
        self.f.readline()
        self.rpc("qmp_capabilities")

    def rpc(self, cmd, **kw):
        self.f.write((json.dumps({"execute": cmd, "arguments": kw}) + "\n").encode())
        self.f.flush()
        while True:
            line = self.f.readline()
            if not line:
                raise RuntimeError("QMP disconnected")
            res = json.loads(line)
            if "error" in res:
                raise RuntimeError(str(res["error"]))
            if "return" in res:
                return res["return"]

    def key(self, k):
        self.rpc("human-monitor-command", **{"command-line": "sendkey " + k + " 35"})
        time.sleep(.075)

    def type_text(self, text):
        special = {" ": "spc", "/": "slash", "-": "minus", ".": "dot"}
        for c in text:
            if c in special:
                k = special[c]
            elif c.isascii() and c.isalnum():
                k = "shift-" + c.lower() if c.isupper() else c
            else:
                raise ValueError(c)
            self.key(k)

    def shot(self, name):
        ppm = out / (name + ".ppm")
        self.rpc("screendump", filename=str(ppm))
        subprocess.run(["convert", str(ppm), str(out / (name + ".png"))], check=True)
        ppm.unlink()

    def read_serial(self):
        return self.serial.read_text(errors="replace") if self.serial.exists() else ""

    def close(self):
        if self.p.poll() is None:
            self.p.terminate()
        try:
            self.p.wait(timeout=15)
        except subprocess.TimeoutExpired:
            self.p.kill()
            self.p.wait()
        self.f.close()
        self.s.close()
        self.log.close()
        pathlib.Path(self.path).unlink(missing_ok=True)

vm = None
try:
    iso = qa_boot_media(iso)
    vm = VM("install", True)
    time.sleep(150)
    vm.shot("01-live")
    vm.rpc("device_add", driver="usb-storage", id="qa_disk", drive="qa_media", bus="qa_usb.0")
    time.sleep(10)
    vm.key("esc")
    vm.key("ctrl-alt-t")
    time.sleep(5)
    vm.type_text("udisksctl mount -b /dev/disk/by-label/LUMENQA")
    vm.key("ret")
    time.sleep(5)
    vm.shot("02-mounted")
    vm.type_text("bash /run/media/liveuser/LUMENQA/LAUNCH.SH")
    vm.key("ret")
    time.sleep(8)
    vm.shot("02-auth-probe")
    # Switch to the diagnostic console of the disposable QA derivative only.
    # It must never be installed, distributed or used to approve GUI authorization.
    vm.key("ctrl-alt-f9")
    time.sleep(3)
    vm.shot("02-qa-root-console")
    vm.type_text("bash /run/media/liveuser/LUMENQA/ROOT.SH")
    vm.key("ret")
    # Save immediate evidence rather than overwriting it with a blank display.
    for elapsed, delay in [(5,5),(20,15),(60,40),(120,60)]:
        time.sleep(delay)
        if vm.p.poll() is not None:
            break
        vm.shot(f"03-launch-{elapsed:03d}s")
        serial = vm.read_serial()
        if "LUMEN_INSTALL_ERROR" in serial:
            raise RuntimeError("Guest installer preflight failed; inspect extracted console")
        if "LUMEN_INSTALL_START" in serial:
            break
    if "LUMEN_INSTALL_START" not in vm.read_serial():
        raise RuntimeError("Installer launch not confirmed within 120s; inspect guest console")
    print("Guest confirmed Anaconda launch", flush=True)
    deadline = time.monotonic() + 2400
    count = 0
    while vm.p.poll() is None and time.monotonic() < deadline:
        time.sleep(15)
        if "LUMEN_INSTALL_ERROR" in vm.read_serial():
            raise RuntimeError("Anaconda or guest installer returned an error")
        count += 1
        if vm.p.poll() is None and count % 4 == 0:
            vm.shot(f"03-install-progress-{count:03d}")
    if vm.p.poll() is None:
        raise RuntimeError("Installation timed out after confirmed launch; examine evidence")
    if vm.p.returncode != 0 or "LUMEN_INSTALL_START" not in vm.read_serial():
        raise RuntimeError("No successful installer launch evidence")
    vm.close()
    vm = None
    # Cold boot, identical EFI variable store, NO ISO or QA USB connected.
    vm = VM("installed", False)
    deadline = time.monotonic() + 600
    report = ""
    while time.monotonic() < deadline and vm.p.poll() is None:
        time.sleep(15)
        report = vm.read_serial()
        if "LUMEN_INSTALLED_QA_END" in report:
            break
        vm.shot("04-installed-progress")
    if vm.p.poll() is None:
        vm.shot("05-installed")
    if "LUMEN_INSTALLED_QA_BEGIN" not in report or "LUMEN_INSTALLED_QA_END" not in report:
        raise RuntimeError("Installed-system first boot evidence missing")
    report = report.split("LUMEN_INSTALLED_QA_BEGIN", 1)[1].split("LUMEN_INSTALLED_QA_END", 1)[0]
    (out / "installed-report.txt").write_text(report)
    print(report, flush=True)
    if "LUMEN_INSTALLED_QA_RC=0" not in report.splitlines() or any(x.startswith("FAIL ") for x in report.splitlines()):
        raise RuntimeError("Installed-system assertions failed")
    (out / "status.txt").write_text("PASS: isolated Secure Boot installation backend and cold boot; QA-only diagnostic boot; GUI authorization and online QA not approved\n")
except Exception as e:
    (out / "status.txt").write_text("NOT APPROVED: " + str(e) + "\n")
    raise
finally:
    if vm is not None:
        vm.close()
    # Always read evidence after QEMU closes the media, including launch errors.
    dest = out / "installer-console.log"
    result = subprocess.run(["mcopy", "-o", "-i", str(media), "::INSTALL.LOG", str(dest)],
        capture_output=True, text=True)
    if result.returncode:
        print("Guest console file unavailable:", result.stderr.strip(), flush=True)
    elif dest.exists():
        import re
        safe = dest.read_text(errors="replace").replace(password_hash, "[REDACTED_QA_HASH]")
        safe = re.sub(r'\$6\$[^\s]+', '[REDACTED_HASH]', safe)
        dest.write_text(safe)
        print("=== GUEST INSTALLER CONSOLE ===\n" + safe[-12000:], flush=True)
    (out / "PRIVATE-QA-ONLY.iso").unlink(missing_ok=True)
; then
    export LANG=en_US.UTF-8
elif locale -a | grep -Eiq '^C[.]utf-?8 > /tmp/lumen-anaconda-help.txt
grep -E -- 'cmdline|kickstart' /tmp/lumen-anaconda-help.txt
if command -v ksvalidator >/dev/null; then
    echo CHECK_KICKSTART
    ksvalidator /tmp/lumen-install-qa.ks
fi
echo LUMEN_INSTALL_START
printf 'LUMEN_INSTALL_START\n' > /dev/ttyS0
sync
# Explicit noninteractive mode. Preserve SELinux and the local payload directive.
# Do not emit the kickstart or password hash into published logs.
anaconda --cmdline --kickstart=/tmp/lumen-install-qa.ks
echo LUMEN_ANACONDA_RETURNED_SUCCESS
printf 'LUMEN_ANACONDA_RETURNED_SUCCESS\n' > /dev/ttyS0
sync
systemctl poweroff
"""
launcher = r"""#!/bin/bash
set -u
dir=$(cd -- "$(dirname -- "$0")" && pwd)
# Record even sudo failures or missing guest commands, before requesting root.
exec > >(tee "$dir/INSTALL.LOG") 2>&1
echo LUMEN_AUTH_PROBE_BEGIN
id
path=$(command -v anaconda)
echo "ANACONDA_PATH=$path"
sudo -n -l "$path" --kickstart=/usr/share/anaconda/interactive-defaults.ks --webui
echo "LUMEN_INTERACTIVE_SUDO_LIST_RC=$?"
# Read-only authorization probe. Do not launch installation from this session.
sync
echo LUMEN_AUTH_PROBE_END
sync
"""
root_launcher = r"""#!/bin/bash
set -Eeuo pipefail
dir=$(cd -- "$(dirname -- "$0")" && pwd)
exec > >(tee -a "$dir/INSTALL.LOG") 2>&1
test "$(id -u)" -eq 0
grep -qw rd.live.image /proc/cmdline
grep -qw systemd.debug_shell=1 /proc/cmdline
echo LUMEN_QA_ONLY_ROOT_CONSOLE
bash "$dir/INSTALL.SH"
"""
# No host block device, network, shared folders, or arbitrary user-supplied disk is passed to QEMU.
for name, data in [("QA.KS", ks), ("INSTALL.SH", installer), ("LAUNCH.SH", launcher), ("ROOT.SH", root_launcher)]:
    tmp = out / name
    tmp.write_text(data)
    subprocess.run(["mcopy", "-i", str(media), str(tmp), "::" + name], check=True)
    tmp.unlink()

class VM:
    def __init__(self, phase, live):
        self.phase = phase
        self.path = "/tmp/lumen-install-" + secrets.token_hex(6) + ".sock"
        self.log = (out / (phase + "-qemu.log")).open("w")
        self.serial = out / (phase + "-serial.log")
        args = ["qemu-system-x86_64", "-machine", "q35,smm=on", "-accel", "kvm",
            "-cpu", "host", "-smp", "4", "-m", "6144", "-nic", "none",
            "-display", "none", "-device", "virtio-vga", "-no-reboot",
            "-serial", "file:" + str(self.serial), "-qmp", "unix:" + self.path + ",server=on,wait=off",
            "-drive", "if=pflash,format=raw,readonly=on,file=" + str(firmware / "OVMF_CODE_4M.secboot.fd"),
            "-drive", "if=pflash,format=raw,file=" + str(out / "vars.fd"),
            "-global", "driver=cfi.pflash01,property=secure,value=on",
            "-drive", "if=none,id=target,format=qcow2,file=" + str(disk),
            "-device", "virtio-blk-pci,drive=target,serial=LUMENQA018"]
        if live:
            args += ["-cdrom", iso, "-boot", "order=d,strict=on",
                "-device", "qemu-xhci,id=qa_usb",
                "-drive", "if=none,id=qa_media,format=raw,file=" + str(media) + ",cache=writethrough"]
        else:
            args += ["-boot", "order=c,strict=on"]
        (out / (phase + "-command.txt")).write_text(" ".join(args) + "\n")
        self.p = subprocess.Popen(args, stdout=self.log, stderr=subprocess.STDOUT)
        self.s = socket.socket(socket.AF_UNIX)
        for _ in range(150):
            if self.p.poll() is not None:
                raise RuntimeError("QEMU failed to start")
            try:
                self.s.connect(self.path)
                break
            except (FileNotFoundError, ConnectionRefusedError):
                time.sleep(.2)
        else:
            raise RuntimeError("QMP unavailable")
        self.s.settimeout(30)
        self.f = self.s.makefile("rwb")
        self.f.readline()
        self.rpc("qmp_capabilities")

    def rpc(self, cmd, **kw):
        self.f.write((json.dumps({"execute": cmd, "arguments": kw}) + "\n").encode())
        self.f.flush()
        while True:
            line = self.f.readline()
            if not line:
                raise RuntimeError("QMP disconnected")
            res = json.loads(line)
            if "error" in res:
                raise RuntimeError(str(res["error"]))
            if "return" in res:
                return res["return"]

    def key(self, k):
        self.rpc("human-monitor-command", **{"command-line": "sendkey " + k + " 35"})
        time.sleep(.075)

    def type_text(self, text):
        special = {" ": "spc", "/": "slash", "-": "minus", ".": "dot"}
        for c in text:
            if c in special:
                k = special[c]
            elif c.isascii() and c.isalnum():
                k = "shift-" + c.lower() if c.isupper() else c
            else:
                raise ValueError(c)
            self.key(k)

    def shot(self, name):
        ppm = out / (name + ".ppm")
        self.rpc("screendump", filename=str(ppm))
        subprocess.run(["convert", str(ppm), str(out / (name + ".png"))], check=True)
        ppm.unlink()

    def read_serial(self):
        return self.serial.read_text(errors="replace") if self.serial.exists() else ""

    def close(self):
        if self.p.poll() is None:
            self.p.terminate()
        try:
            self.p.wait(timeout=15)
        except subprocess.TimeoutExpired:
            self.p.kill()
            self.p.wait()
        self.f.close()
        self.s.close()
        self.log.close()
        pathlib.Path(self.path).unlink(missing_ok=True)

vm = None
try:
    iso = qa_boot_media(iso)
    vm = VM("install", True)
    time.sleep(150)
    vm.shot("01-live")
    vm.rpc("device_add", driver="usb-storage", id="qa_disk", drive="qa_media", bus="qa_usb.0")
    time.sleep(10)
    vm.key("esc")
    vm.key("ctrl-alt-t")
    time.sleep(5)
    vm.type_text("udisksctl mount -b /dev/disk/by-label/LUMENQA")
    vm.key("ret")
    time.sleep(5)
    vm.shot("02-mounted")
    vm.type_text("bash /run/media/liveuser/LUMENQA/LAUNCH.SH")
    vm.key("ret")
    time.sleep(8)
    vm.shot("02-auth-probe")
    # Switch to the diagnostic console of the disposable QA derivative only.
    # It must never be installed, distributed or used to approve GUI authorization.
    vm.key("ctrl-alt-f9")
    time.sleep(3)
    vm.shot("02-qa-root-console")
    vm.type_text("bash /run/media/liveuser/LUMENQA/ROOT.SH")
    vm.key("ret")
    # Save immediate evidence rather than overwriting it with a blank display.
    for elapsed, delay in [(5,5),(20,15),(60,40),(120,60)]:
        time.sleep(delay)
        if vm.p.poll() is not None:
            break
        vm.shot(f"03-launch-{elapsed:03d}s")
        serial = vm.read_serial()
        if "LUMEN_INSTALL_ERROR" in serial:
            raise RuntimeError("Guest installer preflight failed; inspect extracted console")
        if "LUMEN_INSTALL_START" in serial:
            break
    if "LUMEN_INSTALL_START" not in vm.read_serial():
        raise RuntimeError("Installer launch not confirmed within 120s; inspect guest console")
    print("Guest confirmed Anaconda launch", flush=True)
    deadline = time.monotonic() + 2400
    count = 0
    while vm.p.poll() is None and time.monotonic() < deadline:
        time.sleep(15)
        if "LUMEN_INSTALL_ERROR" in vm.read_serial():
            raise RuntimeError("Anaconda or guest installer returned an error")
        count += 1
        if vm.p.poll() is None and count % 4 == 0:
            vm.shot(f"03-install-progress-{count:03d}")
    if vm.p.poll() is None:
        raise RuntimeError("Installation timed out after confirmed launch; examine evidence")
    if vm.p.returncode != 0 or "LUMEN_INSTALL_START" not in vm.read_serial():
        raise RuntimeError("No successful installer launch evidence")
    vm.close()
    vm = None
    # Cold boot, identical EFI variable store, NO ISO or QA USB connected.
    vm = VM("installed", False)
    deadline = time.monotonic() + 600
    report = ""
    while time.monotonic() < deadline and vm.p.poll() is None:
        time.sleep(15)
        report = vm.read_serial()
        if "LUMEN_INSTALLED_QA_END" in report:
            break
        vm.shot("04-installed-progress")
    if vm.p.poll() is None:
        vm.shot("05-installed")
    if "LUMEN_INSTALLED_QA_BEGIN" not in report or "LUMEN_INSTALLED_QA_END" not in report:
        raise RuntimeError("Installed-system first boot evidence missing")
    report = report.split("LUMEN_INSTALLED_QA_BEGIN", 1)[1].split("LUMEN_INSTALLED_QA_END", 1)[0]
    (out / "installed-report.txt").write_text(report)
    print(report, flush=True)
    if "LUMEN_INSTALLED_QA_RC=0" not in report.splitlines() or any(x.startswith("FAIL ") for x in report.splitlines()):
        raise RuntimeError("Installed-system assertions failed")
    (out / "status.txt").write_text("PASS: isolated Secure Boot installation backend and cold boot; QA-only diagnostic boot; GUI authorization and online QA not approved\n")
except Exception as e:
    (out / "status.txt").write_text("NOT APPROVED: " + str(e) + "\n")
    raise
finally:
    if vm is not None:
        vm.close()
    # Always read evidence after QEMU closes the media, including launch errors.
    dest = out / "installer-console.log"
    result = subprocess.run(["mcopy", "-o", "-i", str(media), "::INSTALL.LOG", str(dest)],
        capture_output=True, text=True)
    if result.returncode:
        print("Guest console file unavailable:", result.stderr.strip(), flush=True)
    elif dest.exists():
        import re
        safe = dest.read_text(errors="replace").replace(password_hash, "[REDACTED_QA_HASH]")
        safe = re.sub(r'\$6\$[^\s]+', '[REDACTED_HASH]', safe)
        dest.write_text(safe)
        print("=== GUEST INSTALLER CONSOLE ===\n" + safe[-12000:], flush=True)
    (out / "PRIVATE-QA-ONLY.iso").unlink(missing_ok=True)
; then
    export LANG=C.UTF-8
else
    echo "No supported UTF-8 locale in Live guest"
    exit 1
fi
export LC_ALL="$LANG"
systemctl set-environment "LANG=$LANG" "LC_ALL=$LC_ALL"
locale
python3 -c 'import locale,os; assert os.environ["LANG"]; locale.setlocale(locale.LC_ALL,""); print("QA_LOCALE_OK",os.environ["LANG"])'
echo CHECK_ANACONDA_OPTIONS
anaconda --help > /tmp/lumen-anaconda-help.txt
grep -E -- 'cmdline|kickstart' /tmp/lumen-anaconda-help.txt
if command -v ksvalidator >/dev/null; then
    echo CHECK_KICKSTART
    ksvalidator /tmp/lumen-install-qa.ks
fi
echo LUMEN_INSTALL_START
printf 'LUMEN_INSTALL_START\n' > /dev/ttyS0
sync
# Explicit noninteractive mode. Preserve SELinux and the local payload directive.
# Do not emit the kickstart or password hash into published logs.
anaconda --cmdline --kickstart=/tmp/lumen-install-qa.ks
echo LUMEN_ANACONDA_RETURNED_SUCCESS
printf 'LUMEN_ANACONDA_RETURNED_SUCCESS\n' > /dev/ttyS0
sync
systemctl poweroff
"""
launcher = r"""#!/bin/bash
set -u
dir=$(cd -- "$(dirname -- "$0")" && pwd)
# Record even sudo failures or missing guest commands, before requesting root.
exec > >(tee "$dir/INSTALL.LOG") 2>&1
echo LUMEN_AUTH_PROBE_BEGIN
id
path=$(command -v anaconda)
echo "ANACONDA_PATH=$path"
sudo -n -l "$path" --kickstart=/usr/share/anaconda/interactive-defaults.ks --webui
echo "LUMEN_INTERACTIVE_SUDO_LIST_RC=$?"
# Read-only authorization probe. Do not launch installation from this session.
sync
echo LUMEN_AUTH_PROBE_END
sync
"""
root_launcher = r"""#!/bin/bash
set -Eeuo pipefail
dir=$(cd -- "$(dirname -- "$0")" && pwd)
exec > >(tee -a "$dir/INSTALL.LOG") 2>&1
test "$(id -u)" -eq 0
grep -qw rd.live.image /proc/cmdline
grep -qw systemd.debug_shell=1 /proc/cmdline
echo LUMEN_QA_ONLY_ROOT_CONSOLE
bash "$dir/INSTALL.SH"
"""
# No host block device, network, shared folders, or arbitrary user-supplied disk is passed to QEMU.
for name, data in [("QA.KS", ks), ("INSTALL.SH", installer), ("LAUNCH.SH", launcher), ("ROOT.SH", root_launcher)]:
    tmp = out / name
    tmp.write_text(data)
    subprocess.run(["mcopy", "-i", str(media), str(tmp), "::" + name], check=True)
    tmp.unlink()

class VM:
    def __init__(self, phase, live):
        self.phase = phase
        self.path = "/tmp/lumen-install-" + secrets.token_hex(6) + ".sock"
        self.log = (out / (phase + "-qemu.log")).open("w")
        self.serial = out / (phase + "-serial.log")
        args = ["qemu-system-x86_64", "-machine", "q35,smm=on", "-accel", "kvm",
            "-cpu", "host", "-smp", "4", "-m", "6144", "-nic", "none",
            "-display", "none", "-device", "virtio-vga", "-no-reboot",
            "-serial", "file:" + str(self.serial), "-qmp", "unix:" + self.path + ",server=on,wait=off",
            "-drive", "if=pflash,format=raw,readonly=on,file=" + str(firmware / "OVMF_CODE_4M.secboot.fd"),
            "-drive", "if=pflash,format=raw,file=" + str(out / "vars.fd"),
            "-global", "driver=cfi.pflash01,property=secure,value=on",
            "-drive", "if=none,id=target,format=qcow2,file=" + str(disk),
            "-device", "virtio-blk-pci,drive=target,serial=LUMENQA018"]
        if live:
            args += ["-cdrom", iso, "-boot", "order=d,strict=on",
                "-device", "qemu-xhci,id=qa_usb",
                "-drive", "if=none,id=qa_media,format=raw,file=" + str(media) + ",cache=writethrough"]
        else:
            args += ["-boot", "order=c,strict=on"]
        (out / (phase + "-command.txt")).write_text(" ".join(args) + "\n")
        self.p = subprocess.Popen(args, stdout=self.log, stderr=subprocess.STDOUT)
        self.s = socket.socket(socket.AF_UNIX)
        for _ in range(150):
            if self.p.poll() is not None:
                raise RuntimeError("QEMU failed to start")
            try:
                self.s.connect(self.path)
                break
            except (FileNotFoundError, ConnectionRefusedError):
                time.sleep(.2)
        else:
            raise RuntimeError("QMP unavailable")
        self.s.settimeout(30)
        self.f = self.s.makefile("rwb")
        self.f.readline()
        self.rpc("qmp_capabilities")

    def rpc(self, cmd, **kw):
        self.f.write((json.dumps({"execute": cmd, "arguments": kw}) + "\n").encode())
        self.f.flush()
        while True:
            line = self.f.readline()
            if not line:
                raise RuntimeError("QMP disconnected")
            res = json.loads(line)
            if "error" in res:
                raise RuntimeError(str(res["error"]))
            if "return" in res:
                return res["return"]

    def key(self, k):
        self.rpc("human-monitor-command", **{"command-line": "sendkey " + k + " 35"})
        time.sleep(.075)

    def type_text(self, text):
        special = {" ": "spc", "/": "slash", "-": "minus", ".": "dot"}
        for c in text:
            if c in special:
                k = special[c]
            elif c.isascii() and c.isalnum():
                k = "shift-" + c.lower() if c.isupper() else c
            else:
                raise ValueError(c)
            self.key(k)

    def shot(self, name):
        ppm = out / (name + ".ppm")
        self.rpc("screendump", filename=str(ppm))
        subprocess.run(["convert", str(ppm), str(out / (name + ".png"))], check=True)
        ppm.unlink()

    def read_serial(self):
        return self.serial.read_text(errors="replace") if self.serial.exists() else ""

    def close(self):
        if self.p.poll() is None:
            self.p.terminate()
        try:
            self.p.wait(timeout=15)
        except subprocess.TimeoutExpired:
            self.p.kill()
            self.p.wait()
        self.f.close()
        self.s.close()
        self.log.close()
        pathlib.Path(self.path).unlink(missing_ok=True)

vm = None
try:
    iso = qa_boot_media(iso)
    vm = VM("install", True)
    time.sleep(150)
    vm.shot("01-live")
    vm.rpc("device_add", driver="usb-storage", id="qa_disk", drive="qa_media", bus="qa_usb.0")
    time.sleep(10)
    vm.key("esc")
    vm.key("ctrl-alt-t")
    time.sleep(5)
    vm.type_text("udisksctl mount -b /dev/disk/by-label/LUMENQA")
    vm.key("ret")
    time.sleep(5)
    vm.shot("02-mounted")
    vm.type_text("bash /run/media/liveuser/LUMENQA/LAUNCH.SH")
    vm.key("ret")
    time.sleep(8)
    vm.shot("02-auth-probe")
    # Switch to the diagnostic console of the disposable QA derivative only.
    # It must never be installed, distributed or used to approve GUI authorization.
    vm.key("ctrl-alt-f9")
    time.sleep(3)
    vm.shot("02-qa-root-console")
    vm.type_text("bash /run/media/liveuser/LUMENQA/ROOT.SH")
    vm.key("ret")
    # Save immediate evidence rather than overwriting it with a blank display.
    for elapsed, delay in [(5,5),(20,15),(60,40),(120,60)]:
        time.sleep(delay)
        if vm.p.poll() is not None:
            break
        vm.shot(f"03-launch-{elapsed:03d}s")
        serial = vm.read_serial()
        if "LUMEN_INSTALL_ERROR" in serial:
            raise RuntimeError("Guest installer preflight failed; inspect extracted console")
        if "LUMEN_INSTALL_START" in serial:
            break
    if "LUMEN_INSTALL_START" not in vm.read_serial():
        raise RuntimeError("Installer launch not confirmed within 120s; inspect guest console")
    print("Guest confirmed Anaconda launch", flush=True)
    deadline = time.monotonic() + 2400
    count = 0
    while vm.p.poll() is None and time.monotonic() < deadline:
        time.sleep(15)
        if "LUMEN_INSTALL_ERROR" in vm.read_serial():
            raise RuntimeError("Anaconda or guest installer returned an error")
        count += 1
        if vm.p.poll() is None and count % 4 == 0:
            vm.shot(f"03-install-progress-{count:03d}")
    if vm.p.poll() is None:
        raise RuntimeError("Installation timed out after confirmed launch; examine evidence")
    if vm.p.returncode != 0 or "LUMEN_INSTALL_START" not in vm.read_serial():
        raise RuntimeError("No successful installer launch evidence")
    vm.close()
    vm = None
    # Cold boot, identical EFI variable store, NO ISO or QA USB connected.
    vm = VM("installed", False)
    deadline = time.monotonic() + 600
    report = ""
    while time.monotonic() < deadline and vm.p.poll() is None:
        time.sleep(15)
        report = vm.read_serial()
        if "LUMEN_INSTALLED_QA_END" in report:
            break
        vm.shot("04-installed-progress")
    if vm.p.poll() is None:
        vm.shot("05-installed")
    if "LUMEN_INSTALLED_QA_BEGIN" not in report or "LUMEN_INSTALLED_QA_END" not in report:
        raise RuntimeError("Installed-system first boot evidence missing")
    report = report.split("LUMEN_INSTALLED_QA_BEGIN", 1)[1].split("LUMEN_INSTALLED_QA_END", 1)[0]
    (out / "installed-report.txt").write_text(report)
    print(report, flush=True)
    if "LUMEN_INSTALLED_QA_RC=0" not in report.splitlines() or any(x.startswith("FAIL ") for x in report.splitlines()):
        raise RuntimeError("Installed-system assertions failed")
    (out / "status.txt").write_text("PASS: isolated Secure Boot installation backend and cold boot; QA-only diagnostic boot; GUI authorization and online QA not approved\n")
except Exception as e:
    (out / "status.txt").write_text("NOT APPROVED: " + str(e) + "\n")
    raise
finally:
    if vm is not None:
        vm.close()
    # Always read evidence after QEMU closes the media, including launch errors.
    dest = out / "installer-console.log"
    result = subprocess.run(["mcopy", "-o", "-i", str(media), "::INSTALL.LOG", str(dest)],
        capture_output=True, text=True)
    if result.returncode:
        print("Guest console file unavailable:", result.stderr.strip(), flush=True)
    elif dest.exists():
        import re
        safe = dest.read_text(errors="replace").replace(password_hash, "[REDACTED_QA_HASH]")
        safe = re.sub(r'\$6\$[^\s]+', '[REDACTED_HASH]', safe)
        dest.write_text(safe)
        print("=== GUEST INSTALLER CONSOLE ===\n" + safe[-12000:], flush=True)
    (out / "PRIVATE-QA-ONLY.iso").unlink(missing_ok=True)
