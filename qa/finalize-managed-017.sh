#!/usr/bin/env bash
# Finalize 0.1.7: isolate policy-conflicting Live hardlinks from protected stores.
set -euo pipefail
[[ $# == 2 ]] || { echo "Usage: $0 original.iso output.iso"; exit 2; }
old=$(realpath "$1")
new=$(realpath -m "$2")
[[ "$old" != "$new" && -f "$old" && ! -e "$new" ]]
mkdir -p "$(dirname "$new")" reports
work=$(mktemp -d "$PWD/lumen-relabel.XXXXXX")
cleanup() {
  if mountpoint -q "$work/verify"; then sudo umount "$work/verify" || true; fi
  sudo rm -rf -- "$work"
}
trap cleanup EXIT
root="$work/root"
xorriso -osirrox on -indev "$old" -extract /LiveOS/squashfs.img "$work/original.squashfs"
sudo unsquashfs -s "$work/original.squashfs" | tee reports/squashfs-before.txt
sudo unsquashfs -d "$root" "$work/original.squashfs"
test -f "$root/etc/selinux/targeted/contexts/files/file_contexts"
test -f "$root/usr/lib/systemd/systemd"
# Scope the bootupd guard to Live sessions only; keep installed-system updates enabled.
dropin="$root/etc/systemd/system/bootloader-update.service.d"
sudo install -d -m 0755 "$dropin"
printf '[Unit]\nConditionKernelCommandLine=!rd.live.image\n' | sudo tee "$dropin/90-lumen-live.conf" > /dev/null
sudo chmod 0644 "$dropin/90-lumen-live.conf"
sudo cat "$dropin/90-lumen-live.conf" | tee reports/bootupd-live-guard.txt
# Preserve mcelog on supported processors; skip unsupported hardware explicitly.
mcedrop="$root/etc/systemd/system/mcelog.service.d"
test -f "$root/usr/lib/systemd/system/mcelog.service"
test -x "$root/usr/sbin/mcelog"
sudo install -d -m 0755 "$mcedrop"
printf '[Service]\nExecCondition=/usr/sbin/mcelog --is-cpu-supported\n' | sudo tee "$mcedrop/90-lumen-cpu-support.conf" > /dev/null
sudo chmod 0644 "$mcedrop/90-lumen-cpu-support.conf"
sudo cat "$mcedrop/90-lumen-cpu-support.conf" | tee reports/mcelog-cpu-guard.txt
# Hash protected stores including content, metadata, ACLs and xattrs.
# Exclude atime/ctime from the deterministic PAX archive.
protected_hash() {
  local p=$1
  local -a stores=()
  for path in sysroot/ostree var/lib/containers/storage; do
    if sudo test -d "$p/$path"; then stores+=("$path"); fi
  done
  test "${#stores[@]}" -gt 0
  sudo tar --sort=name --format=pax --pax-option='delete=atime,delete=ctime,exthdr.name=%d/PaxHeaders/%f' --numeric-owner --xattrs --xattrs-include='*' --acls --selinux -C "$p" -cf - "${stores[@]}" | sha256sum | awk '{print $1}'
}
# RC6.1: offline maintenance only for the disposable Live root; protected stores hashed.
protected_hash "$root" > reports/protected-stores-before.sha256
if [[ "${LUMEN_RC61_LIVE:-0}" == 1 ]]; then
  sudo bash "$(dirname "$(realpath "$0")")/prepare-rc61-live-root.sh" "$root" 2>&1 | tee reports/rc61-live-offline.txt
fi
# Candidate-only regionalization, before relabel and final maintenance stamps.
if [[ "${LUMEN_FUSION2_LIVE:-0}" == 1 ]]; then
  test "${LUMEN_RC61_LIVE:-0}" = 1
  sudo bash "$(dirname "$(realpath "$0")")/prepare-fusion2-live-region.sh" "$root" | tee reports/fusion2-live-region.txt
fi
# Split only paths whose desired labels conflict; never mutate a protected inode.
helper=$(dirname "$(realpath "$0")")/detach-live-hardlinks-017.py
sudo podman run --rm --privileged --security-opt label=disable \
  -v "$root:/tree:rw" -v "$helper:/tmp/detach.py:ro" registry.fedoraproject.org/fedora:45 \
  bash -euc '
    dnf -y install policycoreutils python3
    python3 /tmp/detach.py
    ctx=/tree/etc/selinux/targeted/contexts/files/file_contexts
    setfiles -F -I -E -r /tree -e /tree/var/lib/containers/storage -e /tree/sysroot/ostree "$ctx" /tree
    setfiles -F -I -E -n -v -r /tree -e /tree/var/lib/containers/storage -e /tree/sysroot/ostree "$ctx" /tree > /tmp/verify.txt 2>&1
    cat /tmp/verify.txt
    if grep -Ei "would relabel|would reset|conflicting specifications" /tmp/verify.txt; then exit 1; fi
  ' 2>&1 | tee reports/full-relabel.txt
bash "$(dirname "$(realpath "$0")")/relabel-live-root.sh" "$root"
# RC1: integrate the exact R6-tested change in the same finalization pass.
# No changes to the installed payload or guest authorization policy.
if [[ "${LUMEN_RC1_GUI:-0}" == 1 ]]; then
  sudo python3 "$(dirname "$(realpath "$0")")/patch-live-installer-r4.py" "$root" 2>&1 | tee reports/rc1-gui-patch.txt
fi
# Refresh markers only after relabeling, hardlink detachment and launcher patch.
if [[ "${LUMEN_RC61_LIVE:-0}" == 1 ]]; then
  sudo python3 "$(dirname "$(realpath "$0")")/refresh-rc61-live-stamps.py" "$root" | tee reports/rc61-final-stamps.txt
fi
protected_hash "$root" > reports/protected-stores-after.sha256
cmp reports/protected-stores-before.sha256 reports/protected-stores-after.sha256
# Recompress preserving xattrs, owner IDs, modes and remaining hardlinks.
sudo mksquashfs "$root" "$work/repaired.squashfs" -noappend -comp zstd -b 131072 -xattrs -processors 4 2>&1 | tee reports/squashfs-rebuild.txt
sudo unsquashfs -s "$work/repaired.squashfs" | tee reports/squashfs-after.txt
mkdir "$work/verify"
sudo mount -t squashfs -o loop,ro,nodev,nosuid,noexec "$work/repaired.squashfs" "$work/verify"
# Mandatory validation of the actual compressed filesystem, not the source tree.
sudo python3 - "$work/verify" "${LUMEN_OPTIONAL_AV:-0}" <<'PY' | tee reports/selinux-label-verification.txt
import os, sys
root=sys.argv[1]
expected={
    "/": "root_t",
    "/usr/lib/systemd/systemd": "init_exec_t",
    "/usr/bin/bash": "shell_exec_t",
    "/usr/lib/systemd/system": "systemd_unit_file_t",
    "/usr/lib/systemd/system/lumen-av-update.service": "systemd_unit_file_t",
    "/usr/lib/systemd/system/lumen-av-update.timer": "systemd_unit_file_t",
    "/etc/systemd/system/bootloader-update.service.d/90-lumen-live.conf": "systemd_unit_file_t",
    "/etc/systemd/system/mcelog.service.d/90-lumen-cpu-support.conf": "systemd_unit_file_t",
    "/etc/selinux/config": "selinux_config_t",
    "/etc/selinux/semanage.conf": "selinux_config_t",
    "/etc/selinux/targeted/.policy.sha512": "selinux_config_t",
    "/etc/selinux/targeted/booleans.subs_dist": "selinux_config_t",
    "/etc/selinux/targeted/setrans.conf": "selinux_config_t",
    "/etc/selinux/targeted/contexts/files/file_contexts": "file_context_t",
    "/etc/selinux/targeted/contexts/files/file_contexts.bin": "file_context_t",
    "/etc/selinux/targeted/contexts/files/file_contexts.homedirs": "file_context_t",
    "/etc/selinux/targeted/contexts/files/file_contexts.homedirs.bin": "file_context_t",
    "/etc/selinux/targeted/contexts/files/file_contexts.local": "file_context_t",
    "/etc/selinux/targeted/contexts/files/file_contexts.subs": "file_context_t",
    "/etc/selinux/targeted/contexts/files/file_contexts.subs_dist": "file_context_t",
    "/etc/selinux/targeted/contexts/files/media": "file_context_t",
    "/etc/selinux/targeted/contexts/customizable_types": "default_context_t",
    "/etc/selinux/targeted/contexts/dbus_contexts": "default_context_t",
    "/etc/selinux/targeted/contexts/default_contexts": "default_context_t",
    "/etc/selinux/targeted/contexts/default_type": "default_context_t",
    "/etc/selinux/targeted/contexts/failsafe_context": "default_context_t",
    "/etc/selinux/targeted/contexts/initrc_context": "default_context_t",
    "/etc/selinux/targeted/contexts/lxc_contexts": "default_context_t",
    "/etc/selinux/targeted/contexts/openssh_contexts": "default_context_t",
    "/etc/selinux/targeted/contexts/removable_context": "default_context_t",
    "/etc/selinux/targeted/contexts/securetty_types": "default_context_t",
    "/etc/selinux/targeted/contexts/sepgsql_contexts": "default_context_t",
    "/etc/selinux/targeted/contexts/snapperd_contexts": "default_context_t",
    "/etc/selinux/targeted/contexts/systemd_contexts": "default_context_t",
    "/etc/selinux/targeted/contexts/userhelper_context": "default_context_t",
    "/etc/selinux/targeted/contexts/virtual_domain_context": "default_context_t",
    "/etc/selinux/targeted/contexts/virtual_image_context": "default_context_t",
    "/etc/selinux/targeted/contexts/x_contexts": "default_context_t",
    "/etc/selinux/targeted/contexts/users/container_u": "default_context_t",
    "/etc/selinux/targeted/contexts/users/guest_u": "default_context_t",
    "/etc/selinux/targeted/contexts/users/root": "default_context_t",
    "/etc/selinux/targeted/contexts/users/staff_u": "default_context_t",
    "/etc/selinux/targeted/contexts/users/sysadm_u": "default_context_t",
    "/etc/selinux/targeted/contexts/users/unconfined_u": "default_context_t",
    "/etc/selinux/targeted/contexts/users/user_u": "default_context_t",
    "/etc/selinux/targeted/contexts/users/xguest_u": "default_context_t",
}
if sys.argv[2]=="1":
    for name in ("lumen-av-update.service","lumen-av-update.timer"):
        path="/usr/lib/systemd/system/"+name
        assert not os.path.lexists(root+path), path
        del expected[path]
    assert not os.path.lexists(root+"/usr/lib/tmpfiles.d/lumen-clamav.conf")
    print("LUMEN_OPTIONAL_AV_SQUASHFS=pass")
else:
    assert sys.argv[2]=="0"
for path, want in expected.items():
    value=os.getxattr(root+path, "security.selinux").decode().strip("\x00")
    print(path, value)
    if value.split(":")[2] != want:
        raise SystemExit(f"Unexpected label at {path}: {value}; expected {want}")
with open(root+"/etc/systemd/system/bootloader-update.service.d/90-lumen-live.conf") as f:
    assert f.read() == "[Unit]\nConditionKernelCommandLine=!rd.live.image\n"
with open(root+"/etc/systemd/system/mcelog.service.d/90-lumen-cpu-support.conf") as f:
    assert f.read() == "[Service]\nExecCondition=/usr/sbin/mcelog --is-cpu-supported\n"
print("PASS: critical SELinux labels, bootupd guard and mcelog CPU condition persisted in SquashFS")
PY
if [[ "${LUMEN_RC1_GUI:-0}" == 1 ]]; then
  sudo grep -Fx 'exec liveinst --kickstart=/usr/share/anaconda/interactive-defaults.ks' "$work/verify/usr/bin/lumen-install"
  sudo grep -F 'test "$current" = Enforcing || exit 1' "$work/verify/usr/bin/liveinst"
  sudo python3 - "$work/verify" <<'PY'
import pathlib, os, sys
root=pathlib.Path(sys.argv[1])
for name in ("lumen-install","liveinst"):
    p=root/"usr/bin"/name
    assert p.is_file() and p.stat().st_uid==0 and p.stat().st_mode & 0o111
    assert os.getxattr(p,"security.selinux").decode().split(":")[2]=="bin_t", name
assert (root/"usr/bin/liveinst").samefile(root/"usr/sbin/liveinst") or (root/"usr/bin/liveinst").read_bytes()==(root/"usr/sbin/liveinst").read_bytes()
print("RC1_GUI_COMPRESSED=pass")
PY
fi
if [[ "${LUMEN_RC61_LIVE:-0}" == 1 ]]; then
  sudo python3 - "$work/verify" <<'PY' | tee reports/rc61-live-compressed.txt
import pathlib,sys,os
root=pathlib.Path(sys.argv[1])
assert (root/"etc/locale.conf").read_text()=="LANG=pt_BR.UTF-8\n"
assert (root/"etc/ld.so.cache").stat().st_size>0
for name,label in [("etc/.updated","etc_runtime_t"),("var/.updated","etc_runtime_t"),("etc/ld.so.cache","ld_so_cache_t")]:
    p=root/name
    assert os.getxattr(p,"security.selinux").decode().split(":")[2]==label,name
    if name.endswith(".updated"):
        actual=p.stat().st_mtime_ns
        want=(root/"usr").stat().st_mtime_ns
        assert actual==want, f"{name}: stamp={actual} usr={want}"
        assert f"TIMESTAMP_NSEC={want}" in p.read_text().splitlines(), name
        print(f"RC61_PACKED_STAMP {name}={actual} usr={want}")
assert 'NAME="Lumen Desktop"' in (root/"usr/lib/os-release").read_text().splitlines()
print("RC61_LIVE_COMPRESSED=pass")
PY
fi
if [[ "${LUMEN_FUSION2_LIVE:-0}" == 1 ]]; then
  sudo cmp "$work/verify/etc/xdg/kxkbrc" "$work/verify/usr/share/lumen/fusion2/live-kxkbrc"
  test "$(sudo readlink "$work/verify/etc/localtime")" = ../usr/share/zoneinfo/America/Sao_Paulo
  sudo grep -Fx 'ColorScheme=LumenFusionDark' "$work/verify/etc/xdg/kdeglobals"
  echo FUSION2_LIVE_PACKED_REGION=pass | tee reports/fusion2-live-packed.txt
fi
protected_hash "$work/verify" > reports/protected-stores-compressed.sha256
cmp reports/protected-stores-before.sha256 reports/protected-stores-compressed.sha256
sudo umount "$work/verify"
# Keep original hybrid boot records and EFI boot partition.
xorriso -indev "$old" -outdev "$new" \
  -map "$work/repaired.squashfs" /LiveOS/squashfs.img \
  -boot_image any replay -commit -end 2>&1 | tee reports/iso-repack.txt
implantisomd5 --force "$new"
checkisomd5 "$new" | tee reports/media-integrity.txt
xorriso -indev "$new" -report_el_torito plain -report_system_area plain 2>&1 | tee reports/boot-structure.txt
grep -Eq 'El Torito boot img.*BIOS' reports/boot-structure.txt
grep -Eq 'El Torito boot img.*UEFI' reports/boot-structure.txt
grep -q 'LUMEN-LIVE' reports/boot-structure.txt
# Verify kernel and initramfs are unchanged.
for name in vmlinuz initrd.img; do
  xorriso -osirrox on -indev "$old" -extract "/images/pxeboot/$name" "$work/old-$name"
  xorriso -osirrox on -indev "$new" -extract "/images/pxeboot/$name" "$work/new-$name"
  cmp "$work/old-$name" "$work/new-$name"
done
(cd "$(dirname "$new")" && sha256sum "$(basename "$new")" > SHA256SUMS && sha256sum -c SHA256SUMS)
echo 'PASS: repair and structural checks only; runtime QA still required' | tee reports/status.txt
