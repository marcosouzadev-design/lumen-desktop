#!/usr/bin/env bash
# Derive 0.1.5 from 0.1.4; preserve bootupd guard and add mcelog CPU compatibility check.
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
# Separate hardlinks under /etc before labeling, so a path in /usr cannot
# overwrite its context via the same inode. Do not touch the embedded OCI store.
sudo find "$root/etc" -xdev -type f -links +1 -printf '%i %n %p\n' | tee reports/etc-hardlinks-before.txt
sudo bash -euc '
  while IFS= read -r -d "" p; do
    tmp=$(mktemp -- "$(dirname "$p")/.lumen-relabel.XXXXXX")
    cp -a --reflink=auto -- "$p" "$tmp"
    cmp -- "$p" "$tmp"
    mv -f -- "$tmp" "$p"
  done < <(find "$1/etc" -xdev -type f -links +1 -print0)
' _ "$root"
test -z "$(sudo find "$root/etc" -xdev -type f -links +1 -print -quit)"
# Only relabel /etc from the candidate's own policy. Force checking even if
# a previous run stored a directory digest, and reject hardlink conflicts.
sudo podman run --rm --privileged --security-opt label=disable \
  -v "$root:/tree:rw" registry.fedoraproject.org/fedora:45 \
  bash -euc '
    dnf -y install policycoreutils
    ctx=/tree/etc/selinux/targeted/contexts/files/file_contexts
    setfiles -F -I -E -v -r /tree "$ctx" /tree/etc
    setfiles -F -I -E -n -v -r /tree "$ctx" /tree/etc > /tmp/verify.txt 2>&1
    cat /tmp/verify.txt
    if grep -Ei "would relabel|would reset|conflicting specifications" /tmp/verify.txt; then
      echo "Unresolved /etc label mismatch" >&2
      exit 1
    fi
  ' 2>&1 | tee reports/relabel.txt
# Recompress preserving xattrs, owner IDs, modes and remaining hardlinks.
sudo mksquashfs "$root" "$work/repaired.squashfs" -noappend -comp zstd -b 131072 -xattrs -processors 4 2>&1 | tee reports/squashfs-rebuild.txt
sudo unsquashfs -s "$work/repaired.squashfs" | tee reports/squashfs-after.txt
mkdir "$work/verify"
sudo mount -t squashfs -o loop,ro,nodev,nosuid,noexec "$work/repaired.squashfs" "$work/verify"
# Mandatory validation of the actual compressed filesystem, not the source tree.
sudo python3 - "$work/verify" <<'PY' | tee reports/selinux-label-verification.txt
import os, sys
root=sys.argv[1]
expected={
    "/": "root_t",
    "/usr/lib/systemd/systemd": "init_exec_t",
    "/usr/bin/bash": "shell_exec_t",
    "/usr/lib/systemd/system": "systemd_unit_file_t",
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
