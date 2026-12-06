#!/usr/bin/env bash
# Experimental 0.1.2: replace the Live root OverlayFS with dracut's ext4/dm-snapshot layout.
# Preserve the candidate's file contents, SELinux xattrs, kernel, initrd and boot records.
set -euo pipefail
[[ $# == 2 ]]
old=$(realpath "$1")
new=$(realpath -m "$2")
[[ "$old" != "$new" && -f "$old" && ! -e "$new" ]]
mkdir -p "$(dirname "$new")" reports
work=$(mktemp -d "$PWD/lumen-ext4.XXXXXX")
cleanup() {
  for d in verify-ext verify-squash ext source; do
    if mountpoint -q "$work/$d"; then sudo umount "$work/$d" || true; fi
  done
  sudo rm -rf -- "$work"
}
trap cleanup EXIT
mkdir -p "$work"/{source,ext,verify-squash,verify-ext,pack/LiveOS}
xorriso -osirrox on -indev "$old" -extract /LiveOS/squashfs.img "$work/original.squashfs"
sudo mount -t squashfs -o loop,ro,nodev,nosuid,noexec "$work/original.squashfs" "$work/source"
test -f "$work/source/usr/lib/systemd/systemd"
test -f "$work/source/etc/selinux/targeted/contexts/files/file_contexts"
srcbytes=$(sudo du -sx --apparent-size -B1 "$work/source" | cut -f1)
inodes=$(sudo find "$work/source" -xdev -printf '.' | wc -c)
# 35% headroom plus 2 GiB, rounded up to GiB; allocate only used blocks.
gib=1073741824
size=$(( (srcbytes * 135 / 100 + 2 * gib + gib - 1) / gib * gib ))
printf 'source apparent bytes=%s\nsource entries=%s\next4 virtual bytes=%s\n' "$srcbytes" "$inodes" "$size" | tee reports/rootfs-sizing.txt
df -h | tee reports/disk-before.txt
test "$(df -PB1 "$work" | awk 'NR==2{print $4}')" -gt "$((srcbytes + 12*gib))"
img="$work/pack/LiveOS/rootfs.img"
truncate -s "$size" "$img"
mkfs.ext4 -F -m 0 -N "$((inodes*2+16384))" -O ^orphan_file -E lazy_itable_init=0,lazy_journal_init=0 "$img" | tee reports/mkfs.txt
sudo mount -t ext4 -o loop,nodev,nosuid,noexec "$img" "$work/ext"
sudo rmdir "$work/ext/lost+found"
sudo rsync -aHAXS --numeric-ids "$work/source/" "$work/ext/" 2>&1 | tee reports/copy.txt
# Check file content, modes, hardlinks, owner IDs, xattrs and ACLs.
sudo rsync -aHAXS --numeric-ids --checksum --dry-run --delete --itemize-changes "$work/source/" "$work/ext/" | tee reports/rsync-verification.txt
test ! -s reports/rsync-verification.txt
sudo umount "$work/ext"
e2fsck -fn "$img" | tee reports/ext4-fsck.txt
sudo mksquashfs "$work/pack" "$work/repacked.squashfs" -noappend -comp zstd -b 131072 -processors 4 2>&1 | tee reports/squashfs.txt
sudo mount -t squashfs -o loop,ro,nodev,nosuid,noexec "$work/repacked.squashfs" "$work/verify-squash"
sudo mount -t ext4 -o loop,ro,noload,nodev,nosuid,noexec "$work/verify-squash/LiveOS/rootfs.img" "$work/verify-ext"
sudo python3 - "$work/source" "$work/verify-ext" <<'PY' | tee reports/selinux-verification.txt
import os,sys
src,dst=sys.argv[1:]
paths=['/','/usr/lib/systemd/systemd','/usr/bin/bash','/usr/lib/systemd/system',
       '/etc/selinux','/etc/selinux/targeted/contexts/files/file_contexts']
for p in paths:
    a,b=(os.getxattr(root+p,'security.selinux') for root in (src,dst))
    print(p,a,b)
    if a!=b: raise SystemExit('SELinux xattr mismatch: '+p)
print('PASS: critical SELinux labels survived nested ext4/SquashFS')
PY
sudo umount "$work/verify-ext"
sudo umount "$work/verify-squash"
sudo umount "$work/source"
xorriso -indev "$old" -outdev "$new" -map "$work/repacked.squashfs" /LiveOS/squashfs.img -boot_image any replay -commit -end 2>&1 | tee reports/iso-repack.txt
implantisomd5 --force "$new"
checkisomd5 "$new" | tee reports/media-integrity.txt
xorriso -indev "$new" -report_el_torito plain -report_system_area plain 2>&1 | tee reports/boot-structure.txt
grep -Eq 'El Torito boot img.*BIOS' reports/boot-structure.txt
grep -Eq 'El Torito boot img.*UEFI' reports/boot-structure.txt
grep -q 'LUMEN-LIVE' reports/boot-structure.txt
for name in vmlinuz initrd.img; do
  xorriso -osirrox on -indev "$old" -extract "/images/pxeboot/$name" "$work/old-$name"
  xorriso -osirrox on -indev "$new" -extract "/images/pxeboot/$name" "$work/new-$name"
  cmp "$work/old-$name" "$work/new-$name"
done
(cd "$(dirname "$new")" && sha256sum "$(basename "$new")" > SHA256SUMS && sha256sum -c SHA256SUMS)
echo 'PASS: structural checks only; runtime QA required' | tee reports/status.txt
