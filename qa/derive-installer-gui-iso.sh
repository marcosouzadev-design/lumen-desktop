#!/bin/bash
# Derive only a disposable Live medium, with unchanged signed boot files and embedded payload.
set -Eeuo pipefail
[[ $# == 2 ]]
old=$(realpath "$1")
new=$(realpath -m "$2")
[[ "$old" != "$new" && -f "$old" && ! -e "$new" ]]
here=$(dirname "$(realpath "$0")")
mkdir -p "$(dirname "$new")" evidence
work=$(mktemp -d "$PWD/gui-iso.XXXXXX")
cleanup() {
  if mountpoint -q "$work/verify"; then sudo umount "$work/verify" || true; fi
  sudo rm -rf -- "$work"
}
trap cleanup EXIT
root="$work/root"
xorriso -osirrox on -indev "$old" -extract /LiveOS/squashfs.img "$work/original.squashfs"
sudo unsquashfs -d "$root" "$work/original.squashfs"
protected_hash() {
  local p=$1
  local -a stores=()
  for path in sysroot/ostree var/lib/containers/storage; do
    if sudo test -d "$p/$path"; then stores+=("$path"); fi
  done
  test "${#stores[@]}" -gt 0
  sudo tar --sort=name --format=pax --pax-option='delete=atime,delete=ctime,exthdr.name=%d/PaxHeaders/%f' --numeric-owner --xattrs --xattrs-include='*' --acls --selinux -C "$p" -cf - "${stores[@]}" | sha256sum
}
protected_hash "$root" > evidence/protected-before.txt
sudo python3 "$here/patch-live-installer-r4.py" "$root" 2>&1 | tee evidence/offline-patch.log
protected_hash "$root" > evidence/protected-after.txt
cmp evidence/protected-before.txt evidence/protected-after.txt
sudo mksquashfs "$root" "$work/repaired.squashfs" -noappend -comp zstd -b 131072 -xattrs -processors 4
mkdir "$work/verify"
sudo mount -t squashfs -o loop,ro,nodev,nosuid,noexec "$work/repaired.squashfs" "$work/verify"
protected_hash "$work/verify" > evidence/protected-compressed.txt
cmp evidence/protected-before.txt evidence/protected-compressed.txt
sudo grep -Fx 'exec liveinst --kickstart=/usr/share/anaconda/interactive-defaults.ks' "$work/verify/usr/bin/lumen-install"
sudo umount "$work/verify"
xorriso -indev "$old" -outdev "$new" -map "$work/repaired.squashfs" /LiveOS/squashfs.img -boot_image any replay -commit -end
implantisomd5 --force "$new"
checkisomd5 "$new"
for name in vmlinuz initrd.img; do
  xorriso -osirrox on -indev "$old" -extract "/images/pxeboot/$name" "$work/old-$name"
  xorriso -osirrox on -indev "$new" -extract "/images/pxeboot/$name" "$work/new-$name"
  cmp "$work/old-$name" "$work/new-$name"
done
xorriso -indev "$new" -report_el_torito plain -report_system_area plain 2>&1 | tee evidence/derived-boot-structure.txt
grep -Eq 'El Torito boot img.*BIOS' evidence/derived-boot-structure.txt
grep -Eq 'El Torito boot img.*UEFI' evidence/derived-boot-structure.txt
sha256sum "$new" | tee evidence/derived-sha256.txt
echo GUI_DERIVED_MEDIA=pass
