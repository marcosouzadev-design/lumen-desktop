#!/usr/bin/env python3
"""0.1.8-A: destructive installation ONLY inside an isolated disposable QEMU VM."""
import json, os, pathlib, re, secrets, shlex, shutil, socket, subprocess, sys, tempfile, time

upstream_trial = os.environ.get("LUMEN_QA_UPSTREAM_COMPOSEFS") == "1"
baked_trial = os.environ.get("LUMEN_QA_BAKED_INSTALLER") == "1"
assert not (upstream_trial and baked_trial)
strict_trial = upstream_trial or baked_trial
session_trial = os.environ.get("LUMEN_QA_INSTALLED_SESSION") == "1"
assert not session_trial or baked_trial
native_default_trial = os.environ.get("LUMEN_QA_NATIVE_DEFAULT") == "1"
fusion2_trial = os.environ.get("LUMEN_QA_FUSION2") == "1"
assert not (fusion2_trial and session_trial) or native_default_trial
assert not native_default_trial or session_trial
backup_trial = os.environ.get("LUMEN_QA_BACKUP_RUNTIME") == "1"
assert not backup_trial or session_trial
appearance_trial = os.environ.get("LUMEN_QA_APPEARANCE") == "1"
assert not appearance_trial or session_trial
center_trial = os.environ.get("LUMEN_QA_CENTER_UI") == "1"
assert not center_trial or session_trial
center_preview = os.environ.get("LUMEN_QA_CENTER_PREVIEW") == "1"
assert not center_preview or center_trial
center_session_theme = os.environ.get("LUMEN_QA_CENTER_SESSION_THEME") == "1"
assert not center_session_theme or center_preview
desktop_smoke = os.environ.get("LUMEN_QA_DESKTOP_SMOKE") == "1"
assert not desktop_smoke or session_trial
vm_boot_trial = os.environ.get("LUMEN_QA_VM_GUEST_BOOT") == "1"
assert not vm_boot_trial or session_trial
wine_trial = os.environ.get("LUMEN_QA_WINE_PE") == "1"
assert not wine_trial or (session_trial and not vm_boot_trial and not desktop_smoke)
clamav_trial = os.environ.get("LUMEN_QA_CLAMAV_CONTAINER") == "1"
assert not clamav_trial or (session_trial and not wine_trial and not vm_boot_trial and not desktop_smoke)
profile_trial = os.environ.get("LUMEN_QA_IDLE_PROFILE") == "1"
assert not profile_trial or session_trial
layout_profile = os.environ.get("LUMEN_QA_LAYOUT_PROFILE") == "1"
assert not layout_profile or (profile_trial and not appearance_trial and not center_trial and not desktop_smoke and not vm_boot_trial and not wine_trial and not clamav_trial)
layout_restart = os.environ.get("LUMEN_QA_LAYOUT_RESTART") == "1"
assert not layout_restart or (layout_profile)
software_shell_trial = os.environ.get("LUMEN_QA_SOFTWARE_SHELL") == "1"
assert not software_shell_trial or profile_trial
allocator_trial = os.environ.get("LUMEN_QA_ALLOCATOR_TRIAL") == "1"
assert not allocator_trial or software_shell_trial
grub_namespace_trial = os.environ.get("LUMEN_QA_GRUB_NAMESPACE") == "1"
assert not grub_namespace_trial or (baked_trial and profile_trial and not layout_profile and not software_shell_trial and not allocator_trial)
assert not layout_restart or not (software_shell_trial or allocator_trial)
mandb_trial = os.environ.get("LUMEN_QA_DEFER_MANDB") == "1"
assert not mandb_trial or profile_trial
mandb_product = os.environ.get("LUMEN_QA_MANDB_PRODUCT") == "1"
assert not mandb_product or (profile_trial and not mandb_trial)
luks_trial = os.environ.get("LUMEN_QA_LUKS2") == "1"
assert not luks_trial or (baked_trial and not session_trial and not mandb_trial and not mandb_product)
luks_repeat = os.environ.get("LUMEN_QA_LUKS2_REPEAT") == "1"
assert not luks_repeat or luks_trial
av_online = os.environ.get("LUMEN_QA_AV_ONLINE") == "1"
assert not av_online or (baked_trial and not session_trial and not luks_trial and not mandb_trial and not mandb_product)
optional_av = os.environ.get("LUMEN_QA_OPTIONAL_AV") == "1"
assert not optional_av or (baked_trial and not av_online)
late_unlock = os.environ.get("LUMEN_QA_LUKS2_LATE_UNLOCK") == "1"
assert not late_unlock or luks_repeat
graphical_timer_trial = os.environ.get("LUMEN_QA_GRAPHICAL_TIMER_TRIAL") == "1"
assert not graphical_timer_trial or (luks_repeat and late_unlock and optional_av)
signed_trial = os.environ.get("LUMEN_QA_SIGNED_BOOTC") == "1"
rollback_trial = os.environ.get("LUMEN_QA_LOCAL_ROLLBACK") == "1"
# Combined gate reuses signed four-boot lifecycle, not the separate two-boot
# maintenance trial. Both test types must still run independently when selected.
assert not signed_trial or (optional_av and baked_trial and not rollback_trial and not session_trial and not luks_repeat and not av_online and not mandb_trial and not mandb_product)
signed_encrypted_trial = signed_trial and luks_trial
assert not rollback_trial or (optional_av and baked_trial and not session_trial and not luks_trial and not av_online and not mandb_trial and not mandb_product)
# Unique disposable VM passphrase. Never a user credential or a production key.
luks_passphrase = secrets.token_hex(16) if luks_trial else None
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
failures=()
check() {
    if "$@"; then echo "PASS $*"; else echo "FAIL $*"; failures+=("$*"); rc=1; fi
}
echo "QA_STAGE=$(test -e /etc/lumen-qa/repair-attempted && echo repaired || echo baseline)"
echo "=== Installed boot diagnostics ==="
systemctl get-default
systemctl is-enabled plasmalogin.service display-manager.service || true
systemctl show display-manager.service -p Id -p LoadState -p UnitFileState -p ActiveState
systemctl status display-manager.service systemd-remount-fs.service --no-pager -l || true
journalctl -b -u systemd-remount-fs.service -u bootc-fstab-edit.service -u display-manager.service -u plasmalogin.service --no-pager -n 100 || true
cat /etc/fstab
findmnt -n -o SOURCE,FSTYPE,OPTIONS /sysroot
findmnt -n -o SOURCE,FSTYPE,OPTIONS /var
getent passwd clamupdate
ls -ldZ /var/lib /var/lib/clamav || true
namei -l /var/lib/clamav || true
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
check bash -c 'test "$(systemctl get-default)" = graphical.target'
check systemctl is-active graphical.target
check systemctl is-active display-manager.service
check systemctl is-active plasmalogin.service
check bash -c 'test "$(systemctl show display-manager.service -p Id --value)" = plasmalogin.service'
check bash -c 'findmnt -n -o OPTIONS / | tr , "\\n" | grep -Fx ro'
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
# Never count a repaired VM as an unmodified baseline pass.
# Only this disposable installed disk may receive a single recovery trial.
if (( rc != 0 )) && test ! -e /etc/lumen-qa/repair-attempted; then
    for failure in "${failures[@]}"; do
        case "$failure" in
            'bash -c test "$(systemctl get-default)" = graphical.target'|"systemctl is-active graphical.target"|"systemctl is-active display-manager.service"|"systemctl is-active plasmalogin.service"|"runuser -u clamupdate -- test -w /var/lib/clamav"|'bash -c test "$(systemctl --failed --no-legend --plain | wc -l)" -eq 0') ;;
            *) echo "QA_REPAIR_REFUSED unexpected failure: $failure"; exit "$rc";;
        esac
    done
    echo LUMEN_QA_REPAIR_BEGIN
    touch /etc/lumen-qa/repair-attempted
    # Preserve a precise snapshot. Never mask remount-fs, turn SELinux off,
    # or change the ComposeFS root to writable.
    if systemctl is-failed --quiet systemd-remount-fs.service; then
        if journalctl -b -u systemd-remount-fs.service --no-pager | grep -Ei 'overlay: No changes allowed in reconfigure|overlay.*reconfigur' >/dev/null; then
            python3 - <<'FSTAB_QA'
import pathlib, shlex, shutil, subprocess
p = pathlib.Path("/etc/fstab")
text = p.read_text()
lines = text.splitlines(keepends=True)
roots = [(i, line.split()) for i, line in enumerate(lines)
         if line.strip() and not line.lstrip().startswith("#") and len(line.split()) >= 4 and line.split()[1] == "/"]
if len(roots) != 1:
    raise SystemExit("QA fstab repair refused: expected one root entry")
i, fields = roots[0]
args = dict(x.split("=", 1) for x in shlex.split(pathlib.Path("/proc/cmdline").read_text()) if "=" in x)
if fields[2] != "btrfs" or fields[0] != args.get("root") or not args.get("rootflags"):
    raise SystemExit("QA fstab repair refused: root device/type mismatch")
old = args["rootflags"]
flags = old.split(",")
opts = fields[3].split(",")
subvol = [o.split("=",1)[1].lstrip("/") for o in opts if o.startswith("subvol=")]
current = [o.split("=",1)[1].lstrip("/") for o in flags if o.startswith("subvol=")]
if len(subvol) != 1 or subvol != current:
    raise SystemExit("QA fstab repair refused: subvolume mismatch")
for opt in opts:
    if opt.startswith("subvol=") or opt in ("ro", "rw", "defaults"):
        continue
    if opt in flags:
        continue
    if opt.startswith("compress=") and not any(x.startswith("compress=") for x in flags):
        flags.append(opt)
    else:
        raise SystemExit("QA fstab repair refused: unhandled option " + opt)
if flags != old.split(","):
    subprocess.run(["rpm-ostree", "kargs", "--delete=rootflags="+old, "--append=rootflags="+",".join(flags)], check=True)
shutil.copy2(p, "/etc/lumen-qa/fstab.before")
lines[i] = "# Lumen QA trial (ComposeFS root configured through kernel arguments): " + lines[i]
p.write_text("".join(lines))
print("QA_FSTAB_REPAIR_APPLIED")
FSTAB_QA
            echo "QA_FSTAB_REPAIR_RC=$?"
        else
            echo "QA_FSTAB_REPAIR_SKIPPED: expected overlay error not confirmed"
        fi
    fi
    if ! systemctl is-active --quiet graphical.target || ! systemctl is-active --quiet display-manager.service; then
        # Fedora 45 Kinoite uses Plasma Login Manager, not SDDM.
        # Do not replace a working alias or unmask an unknown service.
        if test "$(systemctl show display-manager.service -p Id --value)" = plasmalogin.service &&
           test "$(systemctl show plasmalogin.service -p LoadState --value)" = loaded &&
           systemctl is-enabled --quiet plasmalogin.service; then
            systemctl set-default graphical.target &&
                test "$(systemctl get-default)" = graphical.target
            echo "QA_GRAPHICAL_REPAIR_RC=$?"
        else
            echo "QA_GRAPHICAL_REPAIR_SKIPPED: expected enabled Plasma Login Manager not found"
        fi
    fi
    if ! runuser -u clamupdate -- test -w /var/lib/clamav; then
        if getent passwd clamupdate && getent group clamupdate && test ! -L /var/lib/clamav; then
            printf 'd /var/lib/clamav 0755 clamupdate clamupdate -\n' > /etc/tmpfiles.d/lumen-qa-clamav.conf
            systemd-tmpfiles --create /etc/tmpfiles.d/lumen-qa-clamav.conf && restorecon -v /var/lib/clamav
            echo "QA_AV_REPAIR_RC=$?"
        fi
    fi
    echo LUMEN_QA_REPAIR_END
    sync
    systemctl poweroff
fi
exit "$rc"
"""
if optional_av:
    # Require absence, rather than accepting a failed or missing AV update.
    start = probe.index("check systemctl is-enabled lumen-av-update.timer\n")
    stop = probe.index("check bash -c 'systemctl show -p ExecCondition", start)
    optional_probe = pathlib.Path(__file__).with_name("verify-optional-av-base.py").read_text()
    compile(optional_probe, "verify-optional-av-base.py", "exec")
    probe = probe[:start] + "check python3 - <<'QA_OPTIONAL_AV'\n" + optional_probe + "QA_OPTIONAL_AV\n" + probe[stop:]
    start = probe.index("/usr/bin/lumen-av status\navrc=$?")
    stop = probe.index("echo LUMEN_INSTALLED_QA_RC=$rc\n", start)
    probe = probe[:start] + probe[stop:]
    probe = probe.replace("getent passwd clamupdate\nls -ldZ /var/lib /var/lib/clamav || true\nnamei -l /var/lib/clamav || true\n", "")
    probe = probe.replace("systemctl status bootloader-update.service mcelog.service lumen-av-update.timer", "systemctl status bootloader-update.service mcelog.service")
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
if luks_trial:
    anchor = "autopart --type=btrfs --noswap\n"
    assert ks.count(anchor) == 1
    ks = ks.replace(anchor, "autopart --type=btrfs --noswap --encrypted --luks-version=luks2 --passphrase=" + luks_passphrase + "\n", 1)
    crypto_probe = pathlib.Path(__file__).with_name("verify-luks2-root.py").read_text()
    compile(crypto_probe, "verify-luks2-root.py", "exec")
    anchor = "echo LUMEN_INSTALLED_QA_RC=$rc\n"
    assert ks.count(anchor) == 1
    crypto_checks = "check python3 - <<'QA_LUKS_PY'\n" + crypto_probe + "QA_LUKS_PY\n"
    if luks_repeat:
        maintenance = pathlib.Path(__file__).with_name("mandb-deferred-trial.py").read_text()
        compile(maintenance, "mandb-deferred-trial.py", "exec")
        persistence = pathlib.Path(__file__).with_name("verify-encrypted-persistence.py").read_text()
        compile(persistence, "verify-encrypted-persistence.py", "exec")
        verb = "verify-graphical-trial" if graphical_timer_trial else "verify-product-encrypted"
        crypto_checks += "check python3 - " + verb + " <<'QA_MANDB_PY'\n" + maintenance + "QA_MANDB_PY\n"
        if graphical_timer_trial:
            post = "set -eu\npython3 - configure-graphical-trial <<'QA_GRAPHICAL_TIMER_PY'\n" + maintenance + "QA_GRAPHICAL_TIMER_PY\n"
            subprocess.run(["bash", "-n"], input=post, text=True, check=True)
            ks += "\n%post --erroronfail --log=/root/lumen-qa-graphical-timer.log\n" + post + "%end\n"
        crypto_checks += "check python3 - <<'QA_PERSIST_PY'\n" + persistence + "QA_PERSIST_PY\n"
        crypto_checks += "systemd-analyze time || true\n"
        # Request orderly poweroff only on successful private QA boots.
        end = "echo LUMEN_INSTALLED_QA_END\nsync\n"
        assert ks.count(end) == 1
        ks = ks.replace(end, end + 'if test "$rc" -eq 0; then\n    sleep 20\n    systemctl poweroff\n    exit 0\nfi\n', 1)
    if signed_encrypted_trial:
        persistence = pathlib.Path(__file__).with_name("verify-encrypted-persistence.py").read_text()
        compile(persistence, "verify-encrypted-persistence.py", "exec")
        crypto_checks += "check python3 - <<'QA_PERSIST_PY'\n" + persistence + "QA_PERSIST_PY\n"
    ks = ks.replace(anchor, crypto_checks + anchor, 1)


if signed_trial:
    fixture = pathlib.Path(os.environ["LUMEN_QA_SIGNED_FIXTURE"]).resolve(strict=True)
    assert (fixture / "ready").is_file()
    signed_host_port = int((fixture / "port").read_text())
    assert 1024 <= signed_host_port <= 65535
    signed_probe = pathlib.Path(__file__).with_name("verify-signed-bootc.py").read_text()
    for name, token in (("ca.crt", "QA_CA_PEM"), ("trusted.pub", "QA_PUB_PEM")):
        pem = (fixture / name).read_text()
        assert pem.startswith("-----BEGIN ") and pem.rstrip().endswith("-----")
        assert signed_probe.count(token) == 1
        signed_probe = signed_probe.replace(token, repr(pem))
    compile(signed_probe, "verify-signed-bootc.py", "exec")
    anchor = "echo LUMEN_INSTALLED_QA_RC=$rc\n"
    assert ks.count(anchor) == 1
    ks = ks.replace(anchor, "if test \"$rc\" -eq 0; then\ncheck python3 - <<'QA_SIGNED_PY'\n" + signed_probe + "QA_SIGNED_PY\nfi\n" + anchor, 1)
    end = "echo LUMEN_INSTALLED_QA_END\nsync\n"
    assert ks.count(end) == 1
    ks = ks.replace(end, end + 'if test "$rc" -eq 0; then\n    sleep 20\n    systemctl poweroff\n    exit 0\nfi\n', 1)
    match = re.search(r"<<'QA_PROBE'\n(.*?)^QA_PROBE$", ks, re.M | re.S)
    assert match
    subprocess.run(["bash", "-n"], input=match.group(1), text=True, check=True)
if rollback_trial:
    rollback_probe = pathlib.Path(__file__).with_name("verify-local-rollback.py").read_text()
    compile(rollback_probe, "verify-local-rollback.py", "exec")
    anchor = "echo LUMEN_INSTALLED_QA_RC=$rc\n"
    assert ks.count(anchor) == 1
    ks = ks.replace(anchor, "if test \"$rc\" -eq 0; then\ncheck python3 - <<'QA_ROLLBACK_PY'\n" + rollback_probe + "QA_ROLLBACK_PY\nfi\n" + anchor, 1)
    end = "echo LUMEN_INSTALLED_QA_END\nsync\n"
    assert ks.count(end) == 1
    ks = ks.replace(end, end + 'if test "$rc" -eq 0; then\n    sleep 20\n    systemctl poweroff\n    exit 0\nfi\n', 1)
if av_online:
    av_probe = pathlib.Path(__file__).with_name("verify-installed-av-online.py").read_text()
    compile(av_probe, "verify-installed-av-online.py", "exec")
    anchor = "echo LUMEN_INSTALLED_QA_RC=$rc\n"
    assert ks.count(anchor) == 1
    ks = ks.replace(anchor, "check python3 - <<'QA_AV_PY'\n" + av_probe + "QA_AV_PY\n" + anchor, 1)
    end = "echo LUMEN_INSTALLED_QA_END\nsync\n"
    assert ks.count(end) == 1
    ks = ks.replace(end, end + 'if test "$rc" -eq 0; then\n    sleep 20\n    systemctl poweroff\n    exit 0\nfi\n', 1)
if upstream_trial:
    # Explicit graphical default; still execute noninteractive backend QA.
    ks = ks.replace("firstboot --disable\n", "firstboot --disable\nxconfig --startxonboot\n", 1)
if strict_trial:
    # Do not treat a later repaired boot as proof of the installer fix.
    ks = ks.replace("if (( rc != 0 )) && test ! -e /etc/lumen-qa/repair-attempted; then", "if false; then", 1)
    ks = ks.replace("check bootc status\n", """check python3 -c 'import pathlib; assert not any(len(x.split()) >= 2 and not x.lstrip().startswith("#") and x.split()[1] == "/" for x in pathlib.Path("/etc/fstab").read_text().splitlines())'
check bash -c 'findmnt -n -o OPTIONS /sysroot | grep -Eq "(^|,)compress=zstd:1(,|$)"'
check bootc status
""", 1)

if session_trial:
    post_fixture = "# QA ONLY: existing Kickstart account, skip the documented setup wizard flag\n# and autologin once for unattended measurement. Never part of product payload.\ngetent passwd lumenqa >/dev/null\ntest -f /usr/share/wayland-sessions/plasma.desktop\ntest ! -e /etc/plasma-setup-done\ntouch /etc/plasma-setup-done\n# Fedora supplies plasmalogin.conf. Preserve it and modify only the three\n# documented KConfig keys inside the disposable QA disk.\ntest -f /etc/plasmalogin.conf\ntest ! -L /etc/plasmalogin.conf\ntest \"$(stat -c %u /etc/plasmalogin.conf)\" -eq 0\ninstall -m 0600 /etc/plasmalogin.conf /root/lumen-qa-plasmalogin.conf.before\ncommand -v kwriteconfig6\ncommand -v kreadconfig6\nkwriteconfig6 --file /etc/plasmalogin.conf --group Autologin --key User lumenqa\nkwriteconfig6 --file /etc/plasmalogin.conf --group Autologin --key Session plasma.desktop\nkwriteconfig6 --file /etc/plasmalogin.conf --group Autologin --key Relogin --type bool false\ntest \"$(kreadconfig6 --file /etc/plasmalogin.conf --group Autologin --key User)\" = lumenqa\ntest \"$(kreadconfig6 --file /etc/plasmalogin.conf --group Autologin --key Session)\" = plasma.desktop\n# KConfig bool reads return status 0=true, 1=false, not stdout.\n# Require an explicitly stored value as well, to distinguish a missing key.\ntest \"$(kreadconfig6 --file /etc/plasmalogin.conf --group Autologin --key Relogin --default MISSING)\" = false\nbool_rc=0\nkreadconfig6 --file /etc/plasmalogin.conf --group Autologin --key Relogin --type bool --default true || bool_rc=$?\ntest \"$bool_rc\" -eq 1\necho QA_AUTOLOGIN_CONFIG=verified\ncat > /etc/lumen-qa/session-test.py <<'QA_SESSION_PY'\n#!/usr/bin/env python3\n\"\"\"Exercise real Plasma in the disposable installed QA account only.\"\"\"\nimport os,pathlib,shutil,subprocess,time\nassert os.getuid()!=0 and \"rd.live.image\" not in pathlib.Path(\"/proc/cmdline\").read_text().split()\nassert os.environ.get(\"USER\")==\"lumenqa\"\nassert os.environ.get(\"XDG_SESSION_TYPE\")==\"wayland\"\nqdbus=shutil.which(\"qdbus6\") or shutil.which(\"qdbus-qt6\") or \"/usr/lib64/qt6/bin/qdbus\"\ndef evaluate(source):\n    p=subprocess.run([qdbus,\"org.kde.plasmashell\",\"/PlasmaShell\",\"org.kde.PlasmaShell.evaluateScript\",source],text=True,capture_output=True,timeout=25)\n    print(p.stdout,p.stderr,flush=True)\n    if p.returncode: raise RuntimeError(\"Plasma evaluateScript failed\")\n    return p.stdout\n# Apply only the shipped script, not a synthetic reconstruction.\nevaluate(pathlib.Path(\"/usr/share/lumen/layout.js\").read_text())\ntime.sleep(3)\n# Independent readback: do not infer success from the apply call exit code alone.\n# Verify the actual panel geometry modes and expected widget types.\nout=evaluate(\"\"\"\n(function(){\n  const ps=panels();\n  const types=p=>p.widgetIds.map(id=>p.widgetById(id).type);\n  const top=ps.filter(p=>p.location===\"top\");\n  const bottom=ps.filter(p=>p.location===\"bottom\");\n  if(ps.length!==2||top.length!==1||bottom.length!==1) throw Error(\"unexpected panels\");\n  if(top[0].lengthMode!==\"fill\"||bottom[0].lengthMode!==\"fit\"||bottom[0].alignment!==\"center\") throw Error(\"unexpected geometry\");\n  for(const name of [\"kickoff\",\"appmenu\",\"panelspacer\",\"systemtray\",\"digitalclock\"])\n    if(!types(top[0]).includes(\"org.kde.plasma.\"+name)) throw Error(\"missing top \"+name);\n  for(const name of [\"icontasks\",\"trash\"])\n    if(!types(bottom[0]).includes(\"org.kde.plasma.\"+name)) throw Error(\"missing dock \"+name);\n  print(\"SIGNATURE_REAL_READBACK=pass\");\n})();\n\"\"\")\nassert \"SIGNATURE_REAL_READBACK=pass\" in out, \"Missing real Plasma readback marker\"\nprint(\"SIGNATURE_RUNTIME=pass\",flush=True)\nQA_SESSION_PY\nchmod 0644 /etc/lumen-qa/session-test.py\nrestorecon -v /etc/plasma-setup-done /etc/plasmalogin.conf /etc/lumen-qa/session-test.py\n"
    session_probe = "echo \"=== Installed real user session and performance ===\"\nuid=$(id -u lumenqa)\necho \"QA_SESSION_UID=$uid\"\necho QA_BOOT_TIMING_INSTALLED\nsystemd-analyze time || true\nsystemd-analyze critical-chain graphical.target || true\necho QA_PRE_SESSION_MEMORY_DIAGNOSTIC\nfree -m\nloginctl list-sessions --no-pager\nsession_ok=0\nfor i in $(seq 1 30); do\n    while read -r session rest; do\n        if test \"$(loginctl show-session \"$session\" -p Name --value)\" = lumenqa &&\n           test \"$(loginctl show-session \"$session\" -p Type --value)\" = wayland &&\n           test \"$(loginctl show-session \"$session\" -p Active --value)\" = yes &&\n           test \"$(loginctl show-session \"$session\" -p Remote --value)\" = no &&\n           test \"$(loginctl show-session \"$session\" -p Seat --value)\" = seat0 &&\n           pgrep -u \"$uid\" -x plasmashell >/dev/null &&\n           pgrep -u \"$uid\" -x kwin_wayland >/dev/null; then\n            loginctl show-session \"$session\" -p Name -p Type -p Class -p Active -p Remote -p Seat\n            session_ok=1\n            break\n        fi\n    done < <(loginctl list-sessions --no-legend --no-pager)\n    test \"$session_ok\" -eq 0 || break\n    sleep 2\ndone\ncheck test \"$session_ok\" -eq 1\nif test \"$session_ok\" -eq 0; then\n    loginctl list-sessions --no-pager\n    journalctl -b -u plasmalogin.service --no-pager -n 100 || true\n    echo QA_SESSION_NOT_MEASURED\nfi\nif test \"$session_ok\" -eq 1; then\n    sleep 30\n    echo QA_PERFORMANCE_BEFORE_LAYOUT\n    systemd-analyze time\n    systemd-analyze critical-chain graphical.target\n    free -m\n    awk '/^MemTotal:/{t=$2}/^MemAvailable:/{a=$2}END{printf \"QA_RAM_USED_ESTIMATE_KIB=%d\\n\",t-a}' /proc/meminfo\n    ps -eo comm,rss --sort=-rss | head -n 20\n    check runuser -u lumenqa -- env USER=lumenqa XDG_SESSION_TYPE=wayland XDG_RUNTIME_DIR=\"/run/user/$uid\" DBUS_SESSION_BUS_ADDRESS=\"unix:path=/run/user/$uid/bus\" python3 /etc/lumen-qa/session-test.py\n    sleep 30\n    echo QA_PERFORMANCE_AFTER_LAYOUT\n    free -m\n    awk '/^MemTotal:/{t=$2}/^MemAvailable:/{a=$2}END{printf \"QA_RAM_USED_ESTIMATE_KIB=%d\\n\",t-a}' /proc/meminfo\n    ps -eo comm,rss --sort=-rss | head -n 20\n    check pgrep -u \"$uid\" -x plasmashell\n    check pgrep -u \"$uid\" -x kwin_wayland\n    check bash -c 'test \"$(systemctl --failed --no-legend --plain | wc -l)\" -eq 0'\nfi\n# This autologin is a QA fixture, not an authentication or OOBE pass.\necho QA_SESSION_AUTOMATED_LOGIN_ONLY\n"
    anchor = "ln -s ../lumen-install-qa.timer /etc/systemd/system/timers.target.wants/lumen-install-qa.timer\n"
    assert ks.count(anchor) == 1
    if native_default_trial:
        # Reuse the exact independent layout readback, but never invoke the
        # manual application script. Only observe the actual first session.
        apply_anchor = 'evaluate(pathlib.Path("/usr/share/lumen/layout.js").read_text())\ntime.sleep(3)\n'
        assert post_fixture.count(apply_anchor)==1
        post_fixture=post_fixture.replace(apply_anchor,
            'assert subprocess.check_output(["kreadconfig6","--file","kdeglobals","--group","KDE","--key","LookAndFeelPackage"],text=True).strip()=="org.lumen.signature.desktop"\n'
            'assert pathlib.Path("/usr/share/plasma/look-and-feel/org.lumen.signature.desktop/contents/layouts/org.kde.plasma.desktop-layout.js").is_file()\n',1)
        marker='print("SIGNATURE_RUNTIME=pass",flush=True)\n'
        assert post_fixture.count(marker)==1
        post_fixture=post_fixture.replace(marker,marker+'print("QA_SIGNATURE_FIRST_LOGIN=pass",flush=True)\n',1)
        # No fixture writes the user's panel configuration or theme.
        assert 'evaluate(pathlib.Path("/usr/share/lumen/layout.js").read_text())' not in post_fixture
    if fusion2_trial:
        # Replace only the test script, not the user's Plasma configuration.
        native = pathlib.Path(__file__).with_name("verify-fusion2-installed.py").read_text()
        compile(native, "verify-fusion2-installed.py", "exec")
        begin = "cat > /etc/lumen-qa/session-test.py <<'QA_SESSION_PY'\n"
        start = post_fixture.index(begin)+len(begin)
        end = post_fixture.index("\nQA_SESSION_PY\n",start)
        post_fixture = post_fixture[:start] + native.rstrip() + post_fixture[end:]
    if backup_trial:
        backup_source=pathlib.Path(__file__).with_name("verify-backup-runtime.py").read_text()
        compile(backup_source,"verify-backup-runtime.py","exec")
        post_fixture += "\ncat > /etc/lumen-qa/backup.py <<'QA_BACKUP_PY'\n" + backup_source + "QA_BACKUP_PY\n"
        post_fixture += "chmod 0644 /etc/lumen-qa/backup.py\nrestorecon /etc/lumen-qa/backup.py\n"
        backup_anchor='    check runuser -u lumenqa -- env USER=lumenqa XDG_SESSION_TYPE=wayland XDG_RUNTIME_DIR="/run/user/$uid" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" python3 /etc/lumen-qa/session-test.py\n'
        assert session_probe.count(backup_anchor)==1
        backup_command=backup_anchor.replace("python3 /etc/lumen-qa/session-test.py","systemd-run --user --wait --pipe --collect --quiet -- /usr/bin/python3 /etc/lumen-qa/backup.py")
        session_probe=session_probe.replace(backup_anchor,backup_anchor+backup_command,1)
    if appearance_trial:
        appearance = pathlib.Path(__file__).with_name("verify-appearance-runtime.py").read_text()
        compile(appearance, "verify-appearance-runtime.py", "exec")
        post_fixture += "\ncat > /etc/lumen-qa/appearance.py <<'QA_APPEARANCE_PY'\n" + appearance + "QA_APPEARANCE_PY\n"
        post_fixture += "chmod 0644 /etc/lumen-qa/appearance.py\nrestorecon /etc/lumen-qa/appearance.py\n"
        appearance_anchor = '    check runuser -u lumenqa -- env USER=lumenqa XDG_SESSION_TYPE=wayland XDG_RUNTIME_DIR="/run/user/$uid" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" python3 /etc/lumen-qa/session-test.py\n'
        assert session_probe.count(appearance_anchor)==1
        session_probe = session_probe.replace(appearance_anchor, appearance_anchor + appearance_anchor.replace("session-test.py","appearance.py"), 1)
    if center_trial:
        center = pathlib.Path(__file__).with_name("verify-center-runtime.py").read_text()
        compile(center, "verify-center-runtime.py", "exec")
        post_fixture += "\ncat > /etc/lumen-qa/center.py <<'QA_CENTER_PY'\n" + center + "QA_CENTER_PY\n"
        post_fixture += "chmod 0644 /etc/lumen-qa/center.py\nrestorecon /etc/lumen-qa/center.py\n"
        center_anchor = '    check runuser -u lumenqa -- env USER=lumenqa XDG_SESSION_TYPE=wayland XDG_RUNTIME_DIR="/run/user/$uid" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" python3 /etc/lumen-qa/session-test.py\n'
        assert session_probe.count(center_anchor)==1
        center_command = center_anchor.replace("session-test.py","center.py")
        if center_preview:
            center_command = center_command.replace("env USER=lumenqa","env LUMEN_QA_CENTER_PREVIEW=1 USER=lumenqa")
        if center_session_theme:
            center_command = center_command.replace("env ","env LUMEN_QA_CENTER_SESSION_THEME=1 ",1)
        session_probe = session_probe.replace(center_anchor, center_anchor + center_command, 1)
    if desktop_smoke:
        desktop_source = pathlib.Path(__file__).with_name("verify-desktop-smoke.py").read_text()
        compile(desktop_source,"verify-desktop-smoke.py","exec")
        post_fixture += "\ncat > /etc/lumen-qa/desktop-smoke.py <<'QA_DESKTOP_PY'\n" + desktop_source + "QA_DESKTOP_PY\n"
        post_fixture += "chmod 0644 /etc/lumen-qa/desktop-smoke.py\nrestorecon /etc/lumen-qa/desktop-smoke.py\n"
        desktop_anchor = '    check runuser -u lumenqa -- env USER=lumenqa XDG_SESSION_TYPE=wayland XDG_RUNTIME_DIR="/run/user/$uid" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" python3 /etc/lumen-qa/session-test.py\n'
        assert session_probe.count(desktop_anchor)==1
        desktop_command = desktop_anchor.replace("session-test.py","desktop-smoke.py")
        # Diagnostic evidence from the root collector, even when user probe fails.
        desktop_command += '    echo QA_LIBVIRT_AVC_DIAGNOSTICS_BEGIN\n    journalctl -b --no-pager -g "avc:.*denied" -n 80 || true\n    if command -v ausearch >/dev/null; then ausearch -m AVC,USER_AVC -ts boot -i | tail -n 100 || true; fi\n    echo QA_LIBVIRT_AVC_DIAGNOSTICS_END\n'
        session_probe = session_probe.replace(desktop_anchor, desktop_anchor + desktop_command,1)
    if vm_boot_trial:
        vm_source=pathlib.Path(__file__).with_name("verify-vm-guest-boot.py").read_text()
        compile(vm_source,"verify-vm-guest-boot.py","exec")
        post_fixture += "\ncat > /etc/lumen-qa/vm-guest.py <<'QA_VM_PY'\n" + vm_source + "QA_VM_PY\n"
        post_fixture += "chmod 0644 /etc/lumen-qa/vm-guest.py\nrestorecon /etc/lumen-qa/vm-guest.py\n"
        vm_anchor='    check runuser -u lumenqa -- env USER=lumenqa XDG_SESSION_TYPE=wayland XDG_RUNTIME_DIR="/run/user/$uid" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" python3 /etc/lumen-qa/session-test.py\n'
        assert session_probe.count(vm_anchor)==1
        vm_command=vm_anchor.replace("python3 /etc/lumen-qa/session-test.py","systemd-run --user --wait --pipe --collect --quiet -- /usr/bin/python3 /etc/lumen-qa/vm-guest.py")
        session_probe=session_probe.replace(vm_anchor,vm_anchor+vm_command,1)
    if wine_trial:
        import base64, hashlib
        wine_source=pathlib.Path(__file__).with_name("verify-wine-pe.py").read_text()
        pe=pathlib.Path(os.environ["LUMEN_QA_PE_FILE"]).read_bytes()
        assert 0<len(pe)<=65536 and pe[:2]==b"MZ"
        for marker,replacement in (("@@LUMEN_PE_BASE64@@",base64.b64encode(pe).decode("ascii")),
                                   ("@@LUMEN_PE_SHA256@@",hashlib.sha256(pe).hexdigest())):
            assert wine_source.count(marker)==1
            wine_source=wine_source.replace(marker,replacement,1)
        compile(wine_source,"verify-wine-pe.py","exec")
        post_fixture += "\ncat > /etc/lumen-qa/wine-pe.py <<'QA_WINE_PY'\n" + wine_source + "QA_WINE_PY\n"
        post_fixture += "chmod 0644 /etc/lumen-qa/wine-pe.py\nrestorecon /etc/lumen-qa/wine-pe.py\n"
        wine_anchor='    check runuser -u lumenqa -- env USER=lumenqa XDG_SESSION_TYPE=wayland XDG_RUNTIME_DIR="/run/user/$uid" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" python3 /etc/lumen-qa/session-test.py\n'
        assert session_probe.count(wine_anchor)==1
        wine_command=wine_anchor.replace("python3 /etc/lumen-qa/session-test.py","systemd-run --user --wait --pipe --collect --quiet -- /usr/bin/python3 /etc/lumen-qa/wine-pe.py")
        session_probe=session_probe.replace(wine_anchor,wine_anchor+wine_command,1)
    if clamav_trial:
        clamav_source=pathlib.Path(__file__).with_name("verify-clamav-container.py").read_text()
        compile(clamav_source,"verify-clamav-container.py","exec")
        post_fixture += "\ncat > /etc/lumen-qa/clamav-container.py <<'QA_CLAMAV_PY'\n" + clamav_source + "QA_CLAMAV_PY\n"
        post_fixture += "chmod 0644 /etc/lumen-qa/clamav-container.py\nrestorecon /etc/lumen-qa/clamav-container.py\n"
        clamav_anchor='    check runuser -u lumenqa -- env USER=lumenqa XDG_SESSION_TYPE=wayland XDG_RUNTIME_DIR="/run/user/$uid" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" python3 /etc/lumen-qa/session-test.py\n'
        assert session_probe.count(clamav_anchor)==1
        clamav_command=clamav_anchor.replace("python3 /etc/lumen-qa/session-test.py","systemd-run --user --wait --pipe --collect --quiet -- /usr/bin/python3 /etc/lumen-qa/clamav-container.py")
        session_probe=session_probe.replace(clamav_anchor,clamav_anchor+clamav_command,1)
    if software_shell_trial:
        # Disposable QA disk only: do not change the compositor or input services.
        post_fixture += "\ninstall -d -m 0755 /etc/systemd/user/plasma-plasmashell.service.d\nprintf '[Service]\\nEnvironment=QT_QUICK_BACKEND=software\\n' > /etc/systemd/user/plasma-plasmashell.service.d/90-lumen-qa-software.conf\nrestorecon -RF /etc/systemd/user/plasma-plasmashell.service.d\ntouch /etc/lumen-qa/software-shell-trial\n"
    if allocator_trial:
        post_fixture += "\nfor unit in plasma-plasmashell plasma-kwin_wayland; do\n  install -d -m 0755 /etc/systemd/user/$unit.service.d\n  printf '[Service]\\nEnvironment=MALLOC_ARENA_MAX=2\\nEnvironment=LP_NUM_THREADS=2\\n' > /etc/systemd/user/$unit.service.d/91-lumen-qa-allocator.conf\n  restorecon -RF /etc/systemd/user/$unit.service.d\ndone\ntouch /etc/lumen-qa/allocator-trial\n"
    if profile_trial:
        profiler = pathlib.Path(__file__).with_name("profile-installed-idle.py").read_text()
        compile(profiler, "profile-installed-idle.py", "exec")
        post_fixture += "\ncat > /etc/lumen-qa/profile-idle.py <<'QA_IDLE_PY'\n" + profiler + "QA_IDLE_PY\n"
        post_fixture += "chmod 0644 /etc/lumen-qa/profile-idle.py\nrestorecon /etc/lumen-qa/profile-idle.py\n"
        anchor = '    check pgrep -u "$uid" -x plasmashell\n'
        assert session_probe.count(anchor) == 1
        session_probe = session_probe.replace(anchor, "    check python3 /etc/lumen-qa/profile-idle.py\n" + anchor, 1)
        if grub_namespace_trial:
            grub_probe=pathlib.Path(__file__).with_name("verify-grub-private-namespace.py").read_text()
            compile(grub_probe, "verify-grub-private-namespace.py", "exec")
            post_fixture += "\ncat > /etc/lumen-qa/grub-namespace.py <<'QA_GRUB_PY'\n" + grub_probe + "QA_GRUB_PY\n"
            post_fixture += "chmod 0644 /etc/lumen-qa/grub-namespace.py\nrestorecon /etc/lumen-qa/grub-namespace.py\ntouch /etc/lumen-qa/grub-namespace-trial\n"
            session_probe=session_probe.replace(anchor, '    if test "$rc" -eq 0; then\n        check python3 /etc/lumen-qa/grub-namespace.py\n    fi\n'+anchor, 1)
        if layout_profile:
            layout_anchor='    check runuser -u lumenqa -- env USER=lumenqa XDG_SESSION_TYPE=wayland XDG_RUNTIME_DIR="/run/user/$uid" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" python3 /etc/lumen-qa/session-test.py\n'
            assert session_probe.count(layout_anchor)==1
            session_probe=session_probe.replace(layout_anchor,
                "    echo QA_LAYOUT_PROFILE_BEFORE_BEGIN\n    check python3 /etc/lumen-qa/profile-idle.py\n    echo QA_LAYOUT_PROFILE_BEFORE_END\n"
                +layout_anchor+"    echo QA_LAYOUT_PROFILE_AFTER_BEGIN\n",1)
            session_probe=session_probe.replace(anchor,"    echo QA_LAYOUT_PROFILE_AFTER_END\n"+anchor,1)
            if layout_restart:
                restart_source=pathlib.Path(__file__).with_name("verify-shell-restart.py").read_text()
                compile(restart_source,"verify-shell-restart.py","exec")
                post_fixture += "\ncat > /etc/lumen-qa/shell-restart.py <<'QA_SHELL_RESTART_PY'\n" + restart_source + "QA_SHELL_RESTART_PY\n"
                post_fixture += "chmod 0644 /etc/lumen-qa/shell-restart.py\nrestorecon /etc/lumen-qa/shell-restart.py\n"
                restart_command=layout_anchor.replace("session-test.py","shell-restart.py")
                session_probe=session_probe.replace(anchor,restart_command+
                    "    echo QA_LAYOUT_PROFILE_RESTART_BEGIN\n    check python3 /etc/lumen-qa/profile-idle.py\n    echo QA_LAYOUT_PROFILE_RESTART_END\n"+anchor,1)
    if mandb_trial or mandb_product:
        deferred = pathlib.Path(__file__).with_name("mandb-deferred-trial.py").read_text()
        compile(deferred, "mandb-deferred-trial.py", "exec")
        post_fixture += "\ncat > /etc/lumen-qa/mandb-defer.py <<'QA_MANDB_PY'\n" + deferred + "QA_MANDB_PY\n"
        if mandb_trial:
            post_fixture += "python3 /etc/lumen-qa/mandb-defer.py configure\n"
        # Paired profiling invokes the same profiler twice. Complete scheduled
        # maintenance BEFORE either sample set, using its unique phase marker.
        # Single-profile runs preserve the original placement.
        anchor = ('    echo QA_LAYOUT_PROFILE_BEFORE_BEGIN\n' if layout_profile
                  else '    check python3 /etc/lumen-qa/profile-idle.py\n')
        assert session_probe.count(anchor) == 1
        verb = "verify-product" if mandb_product else "verify"
        session_probe = session_probe.replace(anchor, f"    check python3 /etc/lumen-qa/mandb-defer.py {verb}\n" + anchor, 1)
    # Exercise exactly the same KConfig writes and reads in Live, on a temporary
    # file, BEFORE partitioning or installing. Do not touch Live login settings.
    start = post_fixture.index("command -v kwriteconfig6\n")
    stop = post_fixture.index("echo QA_AUTOLOGIN_CONFIG=verified\n", start)
    kconfig_preflight = "set -Eeuo pipefail\ncfg=$(mktemp /tmp/lumen-kconfig-qa.XXXXXXXX)\ntrap 'rm -f -- \"$cfg\"' EXIT\n"
    kconfig_preflight += post_fixture[start:stop].replace("/etc/plasmalogin.conf", '"$cfg"')
    kconfig_preflight += "echo QA_KCONFIG_PREFLIGHT=pass\n"
    subprocess.run(["bash", "-n"], input=kconfig_preflight, text=True, check=True)
    # Never let setup/autologin preparation prevent baseline collector activation.
    # Separate %post and record a durable completion marker.
    fixture = "%post --erroronfail --log=/root/lumen-session-post.log\nset -eux\n" + post_fixture
    fixture += "touch /etc/lumen-qa/session-fixture-ready\n%end\n"
    ks = ks.rstrip() + "\n" + fixture
    # Validate the assembled Kickstart post bodies, including nested heredocs,
    # before sending a destructive install to QEMU.
    posts = re.findall(r"^%post[^\n]*\n(.*?)^%end[ \t]*$", ks, re.M | re.S)
    assert len(posts) == 2, "Expected baseline and session post scripts"
    for body in posts:
        subprocess.run(["bash", "-n"], input=body, text=True, check=True)
    print("QA_SESSION_POST_SYNTAX=pass", flush=True)
    anchor = "echo LUMEN_INSTALLED_QA_RC=$rc\n"
    assert ks.count(anchor) == 1
    session_diagnostics = """echo "=== Session fixture diagnostics ==="
check test -f /etc/lumen-qa/session-fixture-ready
ls -ldZ /etc/lumen-qa /etc/lumen-qa/session-test.py /etc/plasma-setup-done /etc/plasmalogin.conf || true
systemctl status lumen-install-qa.timer plasma-setup.service plasmalogin.service --no-pager -l || true
journalctl -b -u plasma-setup.service -u plasmalogin.service -u lumen-install-qa.service --no-pager -n 80 || true
if test -f /root/lumen-session-post.log; then
    echo QA_SESSION_POST_LOG_BEGIN
    tail -n 100 /root/lumen-session-post.log
    echo QA_SESSION_POST_LOG_END
fi
"""
    ks = ks.replace(anchor, session_diagnostics + session_probe + anchor, 1)
    # Revalidate both complete post bodies after the probe injection as well.
    posts = re.findall(r"^%post[^\n]*\n(.*?)^%end[ \t]*$", ks, re.M | re.S)
    assert len(posts) == 2
    for body in posts:
        subprocess.run(["bash", "-n"], input=body, text=True, check=True)
    # Validate the nested first-boot script independently, not just the outer heredoc.
    match = re.search(r"<<'QA_PROBE'\n(.*?)^QA_PROBE$", ks, re.M | re.S)
    assert match
    subprocess.run(["bash", "-n"], input=match.group(1), text=True, check=True)
    print("QA_SESSION_ASSEMBLED_PROBE=pass", flush=True)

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
if test -f "$dir/BAKED.QA"; then
    test "${#directives[@]}" -eq 2
    test "${directives[1]}" = 'xconfig --startxonboot'
    test -s /usr/share/lumen-installer/patched-modules.sha256
    grep -Fx 'R3=48113531953' /usr/share/lumen-installer/qualification.txt
    sha256sum -c /usr/share/lumen-installer/patched-modules.sha256
    test ! -e "$dir/PATCH.JSON"
    echo QA_BAKED_INSTALLER=verified
else
    test "${#directives[@]}" -eq 1
fi
payload=$(grep -E '^bootc ' "$sourceks")
printf '%s\n' "$payload" | grep -F 'containers-storage:localhost/lumen-desktop:0.1'
podman image exists localhost/lumen-desktop:0.1
echo LOCAL_PAYLOAD_PRESENT
umask 077
cp "$dir/QA.KS" /tmp/lumen-install-qa.ks
printf '\n%s\n' "$payload" >> /tmp/lumen-install-qa.ks
if test -f "$dir/BAKED.QA"; then
    # Consume the product's graphical preference, not a QA-only override.
    printf '%s\n' "${directives[1]}" >> /tmp/lumen-install-qa.ks
fi
# Validate the actual guest parser, not the host Fedora version.
echo CHECK_INSTALLER_LOCALE
# Diagnostic root console has no inherited graphical session locale.
available=$(locale -a)
if grep -Eiq '^en_US[.]utf-?8$' <<< "$available"; then
    export LANG=en_US.UTF-8
elif grep -Eiq '^C[.]utf-?8$' <<< "$available"; then
    export LANG=C.UTF-8
else
    echo "No supported UTF-8 locale in Live guest"
    exit 1
fi
export LC_ALL="$LANG"
systemctl set-environment "LANG=$LANG" "LC_ALL=$LC_ALL"
locale
python3 -c 'import locale,os; assert os.environ["LANG"]; locale.setlocale(locale.LC_ALL,""); print("QA_LOCALE_OK",os.environ["LANG"])'
if test -f "$dir/PATCH.JSON"; then
    echo QA_UPSTREAM_PATCH_BEGIN
    # Strict patch must match all original source hunks before any write.
    # Apply before starting the Anaconda D-Bus modules or the installer.
    python3 "$dir/PATCH.PY" "$dir/PATCH.JSON"
fi
if test -f "$dir/KCONFIG.SH"; then
    bash "$dir/KCONFIG.SH"
fi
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
echo CHECK_SELINUX_ENTRYPOINTS
id -Z
rpm -q selinux-policy-targeted bootc anaconda
ls -lZ /usr/bin/anaconda /usr/bin/bootc
matchpathcon /usr/bin/anaconda /usr/bin/bootc
echo QA_INSTALLER_START_DIRECT_SYSTEMD
# Fedora policy provides init_t -> install_t for install_exec_t, unlike
# the unconfined_service_t domain of the diagnostic shell (upstream #3349).
# Launch the actual executable directly, not a shell or an env wrapper.
# Keep journal output rather than inheriting the shell's USB/TTY descriptors.
unit=lumen-qa-anaconda.service
systemd-run --unit="$unit" --wait --setenv="LANG=$LANG" --setenv="LC_ALL=$LC_ALL" \
    --property=StandardInput=null --property=StandardOutput=journal --property=StandardError=journal \
    /usr/bin/anaconda --cmdline --kickstart=/tmp/lumen-install-qa.ks &
installer_pid=$!
while kill -0 "$installer_pid" 2>/dev/null; do
    systemctl show "$unit" -p MainPID -p ActiveState -p SubState || true
    ps -eZ | grep -E 'anaconda|bootc' || true
    sync
    sleep 5
done
result=0
wait "$installer_pid" || result=$?
journalctl -u "$unit" --no-pager -o cat || true
# Collect denial diagnostics, not a policy generated from audit2allow.
journalctl -k --no-pager | grep -Ei 'avc:.*denied|SELinux' | tail -n 80 || true
for log in /tmp/anaconda.log /tmp/storage.log /tmp/program.log /tmp/payload.log; do
    if test -f "$log"; then
        echo "=== $log (tail) ==="
        tail -n 100 "$log"
    fi
done
test "$(getenforce)" = Enforcing
test "$result" -eq 0
echo LUMEN_ANACONDA_RETURNED_SUCCESS
printf 'LUMEN_ANACONDA_RETURNED_SUCCESS\n' > /dev/ttyS0
sync
# Kickstart poweroff is the single owner of shutdown. Anaconda may have
# already queued it; a second request races with the shutdown transaction.
# The host still requires QEMU to exit cleanly and the cold-boot probe to pass.
exit 0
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
qa_files = [("QA.KS", ks), ("INSTALL.SH", installer), ("LAUNCH.SH", launcher), ("ROOT.SH", root_launcher)]
if upstream_trial:
    here = pathlib.Path(__file__).resolve().parent
    qa_files += [("PATCH.PY", (here / "apply-anaconda-upstream-qa.py").read_text()),
                 ("PATCH.JSON", (here / "anaconda-composefs-upstream.json").read_text())]
if baked_trial:
    qa_files += [("BAKED.QA", "Verify build-integrated installer; no runtime patch\n")]
if session_trial:
    qa_files += [("KCONFIG.SH", kconfig_preflight)]
for name, data in qa_files:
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
        if (av_online or wine_trial or clamav_trial) and phase == "installed" and not live:
            # Outbound NAT on this disposable installed VM only. No forwarded ports.
            i = args.index("-nic")
            assert args[i+1] == "none"
            args[i+1] = "user,model=virtio-net-pci"
        if signed_trial and not live:
            i = args.index("-nic")
            assert args[i+1] == "none"
            args[i+1] = f"user,model=virtio-net-pci,restrict=on,guestfwd=tcp:10.0.2.100:5000-cmd:nc 127.0.0.1 {signed_host_port}"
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
        special = {" ": "spc", "/": ("kp_divide" if fusion2_trial else "slash"), "-": "minus", ".": "dot"}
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
        value = self.serial.read_text(errors="replace") if self.serial.exists() else ""
        return value.replace(luks_passphrase, "[REDACTED_QA_KEY]") if luks_trial else value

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
    final_serial = vm.read_serial()
    if "LUMEN_INSTALL_ERROR" in final_serial:
        raise RuntimeError("Guest installer reported an error before shutdown")
    if vm.p.returncode != 0 or "LUMEN_INSTALL_START" not in final_serial:
        raise RuntimeError("No successful installer launch evidence")
    print("QA_INSTALL_VM_EXIT=clean; cold boot still required", flush=True)
    vm.close()
    vm = None
    # Baseline report and optional recovery trial, same disk and EFI state.
    # NO ISO or QA USB connected for either boot.
    baseline_ok = False
    boot_ids = []
    crypto_ids = []
    signed_luks_ids = []
    phases = ("installed", "installed-second", "installed-rollback") if rollback_trial else (("installed", "installed-second") if (luks_repeat or av_online) else ("installed", "installed-repair"))
    if signed_trial:
        phases = ("installed", "installed-second", "installed-updated", "installed-rollback")
    for phase in phases:
        vm = VM(phase, False)
        if luks_trial:
            assert phase in (("installed", "installed-second", "installed-updated", "installed-rollback") if signed_encrypted_trial else ("installed", "installed-second"))
            # A single keyboard attempt in an isolated VM. Capture the pre-unlock
            # screen; do not send a credential to any real disk or remote host.
            delay = 90 if late_unlock and phase == "installed-second" else 45
            print(f"QA_LUKS_UNLOCK_DELAY_SECONDS={delay}", flush=True)
            time.sleep(delay)
            if vm.p.poll() is not None or "LUMEN_INSTALLED_QA_BEGIN" in vm.read_serial():
                raise RuntimeError("Unexpected encrypted boot state before unlock")
            vm.shot(phase + "-before-unlock")
            vm.type_text(luks_passphrase)
            vm.key("ret")
            print("QA_LUKS_UNLOCK_INPUT=sent-once", flush=True)
        deadline = time.monotonic() + (2700 if signed_trial else (2100 if rollback_trial else (2100 if (wine_trial or clamav_trial) else (1100 if av_online else 600))))
        report = ""
        desktop_captures=set()
        while time.monotonic() < deadline:
            report = vm.read_serial()
            if desktop_smoke and vm.p.poll() is None:
                for name in ("search","overview"):
                    if name not in desktop_captures and "QA_DESKTOP_CAPTURE="+name in report:
                        vm.shot("desktop-"+name)
                        desktop_captures.add(name)
            if "LUMEN_INSTALLED_QA_END" in report or vm.p.poll() is not None:
                break
            time.sleep(1 if desktop_smoke else 10)
        if vm.p.poll() is None:
            vm.shot(phase + "-screen")
        if "LUMEN_INSTALLED_QA_BEGIN" not in report or "LUMEN_INSTALLED_QA_END" not in report:
            # Preserve partial serial evidence and distinguish a missing collector
            # from an interrupted probe; never promote either to PASS.
            (out / (phase + "-partial-report.txt")).write_text(report)
            if "LUMEN_INSTALLED_QA_BEGIN" not in report:
                print("QA_EVIDENCE_FAILURE=collector-never-started-or-no-serial-output", flush=True)
            else:
                print("QA_EVIDENCE_FAILURE=collector-started-but-incomplete", flush=True)
            if session_trial and vm.p.poll() is None:
                # Wake the locked screen for a second diagnostic capture. No
                # credential entry, no changes to the installed security policy.
                vm.key("esc")
                time.sleep(3)
                vm.shot("installed-evidence-timeout-wake")
            raise RuntimeError(phase + ": installed-system evidence missing")
        report = report.split("LUMEN_INSTALLED_QA_BEGIN", 1)[1].split("LUMEN_INSTALLED_QA_END", 1)[0]
        (out / (phase + "-report.txt")).write_text(report)
        # The report retains the bounded PNG transfer; omit encoded lines from console.
        console_report="\n".join(line for line in report.splitlines() if not line.startswith("QA_CENTER_PNG_PART="))
        print("=== " + phase + " ===\n" + console_report, flush=True)
        passed = "LUMEN_INSTALLED_QA_RC=0" in report.splitlines() and not any(x.startswith("FAIL ") for x in report.splitlines())
        if phase == "installed-repair":
            if passed:
                (out / "repair-trial.txt").write_text("PASS: recovery trial only; original installed baseline failed\n")
                raise RuntimeError("Original baseline NOT APPROVED; recovery trial passed")
            raise RuntimeError("Original baseline and recovery trial NOT APPROVED")
        baseline_ok = passed
        if passed:
            if signed_trial:
                ids = re.findall(r"^QA_SIGNED_BOOT_ID=([0-9a-f-]{36})$", report, re.M)
                digests = re.findall(r"^QA_SIGNED_BOOT_DIGEST=(sha256:[0-9a-f]{64})$", report, re.M)
                assert len(ids) == len(digests) == 1
                boot_ids.extend(ids)
                crypto_ids.extend(digests)
                expected = {"installed":"switch-staged", "installed-second":"upgrade-staged",
                            "installed-updated":"rollback-queued", "installed-rollback":"restored"}[phase]
                assert "QA_SIGNED_BOOTC=" + expected in report.splitlines()
                assert "LUMEN_OPTIONAL_AV_RUNTIME=pass" in report.splitlines()
                if signed_encrypted_trial:
                    disks = re.findall(r"^QA_LUKS_CONTAINER_UUID=([0-9a-f-]{36})$", report, re.M)
                    persistence_ids = re.findall(r"^QA_PERSIST_BOOT_ID=([0-9a-f-]{36})$", report, re.M)
                    assert len(disks) == 1 and persistence_ids == ids
                    signed_luks_ids.extend(disks)
                    assert "QA_LUKS2_ROOT=pass" in report.splitlines()
                    expected_persistence = "created" if phase == "installed" else "verified"
                    assert "QA_ENCRYPTED_PERSISTENCE=" + expected_persistence in report.splitlines()
                    if phase in ("installed", "installed-second"):
                        assert "QA_BOOTC_UNSIGNED_REJECTED=pass" in report.splitlines()
                vm.p.wait(timeout=120)
                assert vm.p.returncode == 0
                vm.close()
                vm = None
                if phase != "installed-rollback":
                    continue
                assert len(set(boot_ids)) == 4 and len(set(crypto_ids)) == 3
                assert crypto_ids[1] == crypto_ids[3]
                print("QA_SIGNED_BOOTC_FOUR_BOOTS=pass", flush=True)
                if signed_encrypted_trial:
                    assert len(signed_luks_ids) == 4 and len(set(signed_luks_ids)) == 1
                    print("QA_SIGNED_BOOTC_LUKS2_FOUR_BOOTS=pass", flush=True)
            if rollback_trial:
                ids = re.findall(r"^QA_ROLLBACK_BOOT_ID=([0-9a-f-]{36})$", report, re.M)
                digests = re.findall(r"^QA_ROLLBACK_BOOT_DIGEST=(sha256:[0-9a-f]{64})$", report, re.M)
                assert len(ids) == len(digests) == 1
                boot_ids.extend(ids)
                crypto_ids.extend(digests)
                expected = {"installed":"staged", "installed-second":"rollback-queued", "installed-rollback":"restored"}[phase]
                assert "QA_LOCAL_ROLLBACK=" + expected in report.splitlines()
                assert "LUMEN_OPTIONAL_AV_RUNTIME=pass" in report.splitlines()
                vm.p.wait(timeout=120)
                assert vm.p.returncode == 0
                vm.close()
                vm = None
                if phase != "installed-rollback":
                    continue
                assert len(set(boot_ids)) == 3
                assert crypto_ids[0] != crypto_ids[1] and crypto_ids[0] == crypto_ids[2]
                print("QA_LOCAL_ROLLBACK_THREE_BOOTS=pass", flush=True)
            if luks_repeat:
                ids = re.findall(r"^QA_PERSIST_BOOT_ID=([0-9a-f-]{36})$", report, re.M)
                disks = re.findall(r"^QA_LUKS_CONTAINER_UUID=([0-9a-f-]{36})$", report, re.M)
                assert len(ids) == len(disks) == 1, "Missing boot or container identity"
                boot_ids.extend(ids)
                crypto_ids.extend(disks)
                expected = "created" if phase == "installed" else "verified"
                assert "QA_ENCRYPTED_PERSISTENCE=" + expected in report.splitlines()
                assert "LUMEN_MANDB_PRODUCT_RUNTIME=pass" in report.splitlines()
                if graphical_timer_trial:
                    assert "QA_GRAPHICAL_TIMER_RUNTIME=pass" in report.splitlines()
                vm.p.wait(timeout=120)
                assert vm.p.returncode == 0, "Encrypted guest did not shut down cleanly"
                vm.close()
                vm = None
                if phase == "installed":
                    continue
                assert len(set(boot_ids)) == 2 and len(set(crypto_ids)) == 1
                print("QA_LUKS2_TWO_COLD_BOOTS=pass", flush=True)
            if av_online:
                ids = re.findall(r"^QA_AV_BOOT_ID=([0-9a-f-]{36})$", report, re.M)
                digests = re.findall(r"^QA_AV_DB_SET_SHA256=([0-9a-f]{64})$", report, re.M)
                assert len(ids) == len(digests) == 1
                boot_ids.extend(ids)
                crypto_ids.extend(digests)
                expected = "online-update" if phase == "installed" else "offline-persistence"
                assert "QA_AV_INSTALLED=" + expected + ":pass" in report.splitlines()
                vm.p.wait(timeout=120)
                assert vm.p.returncode == 0
                vm.close()
                vm = None
                if phase == "installed":
                    continue
                assert len(set(boot_ids)) == 2 and len(set(crypto_ids)) == 1
                print("QA_AV_ONLINE_OFFLINE_TWO_BOOTS=pass", flush=True)
            break
        if strict_trial:
            raise RuntimeError("Installer first boot NOT APPROVED; no recovery attempted")
        # Allow only the explicit repair sequence to shut the VM down.
        deadline = time.monotonic() + 240
        while vm.p.poll() is None and time.monotonic() < deadline:
            if "QA_REPAIR_REFUSED" in vm.read_serial():
                raise RuntimeError("Recovery trial refused; baseline assertions failed")
            time.sleep(5)
        serial = vm.read_serial()
        if vm.p.poll() is None or vm.p.returncode != 0 or "LUMEN_QA_REPAIR_END" not in serial:
            raise RuntimeError("Recovery trial not completed; baseline assertions failed")
        (out / "repair-trial.txt").write_text(serial.split("LUMEN_QA_REPAIR_BEGIN", 1)[-1].split("LUMEN_QA_REPAIR_END",1)[0])
        vm.close()
        vm = None
    if not baseline_ok:
        raise RuntimeError("Baseline not approved")
    if luks_repeat:
        assert len(boot_ids) == 2 and len(set(boot_ids)) == 2 and len(set(crypto_ids)) == 1
        (out / "status.txt").write_text("PASS: encrypted root, persistence, maintenance and two orderly cold boots; interactive GUI and online QA not approved\n")
    elif signed_trial:
        assert len(set(boot_ids)) == 4 and len(crypto_ids) == 4
        assert len(set(crypto_ids)) == 3 and crypto_ids[1] == crypto_ids[3]
        if signed_encrypted_trial:
            assert len(signed_luks_ids) == 4 and len(set(signed_luks_ids)) == 1
            (out / "status.txt").write_text("PASS: LUKS2 root and encrypted persistence across signed bootc switch, unsigned rejection, signed upgrade and rollback; four cold boots; QA registry only\n")
        else:
            (out / "status.txt").write_text("PASS: signed bootc switch, unsigned upgrade rejection, signed upgrade and rollback across four cold boots; QA registry only\n")
    elif rollback_trial:
        assert len(set(boot_ids)) == 3 and len(crypto_ids) == 3
        assert crypto_ids[0] != crypto_ids[1] and crypto_ids[0] == crypto_ids[2]
        (out / "status.txt").write_text("PASS: local atomic deployment and rollback; signed remote updates NOT approved\n")
    elif av_online:
        assert len(boot_ids) == 2 and len(set(boot_ids)) == 2 and len(set(crypto_ids)) == 1
        (out / "status.txt").write_text("PASS: installed managed ClamAV update and offline signature persistence; interactive authorization not approved\n")
    else:
        (out / "status.txt").write_text("PASS: isolated Secure Boot installation backend and cold boot; GUI authorization and online QA not approved\n")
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
        if luks_trial:
            safe = safe.replace(luks_passphrase, "[REDACTED_QA_KEY]")
        dest.write_text(safe)
        print("=== GUEST INSTALLER CONSOLE ===\n" + safe[-12000:], flush=True)
    if luks_trial:
        for log in out.glob("*.log"):
            value = log.read_text(errors="replace")
            if luks_passphrase in value:
                log.write_text(value.replace(luks_passphrase, "[REDACTED_QA_KEY]"))
    (out / "PRIVATE-QA-ONLY.iso").unlink(missing_ok=True)
