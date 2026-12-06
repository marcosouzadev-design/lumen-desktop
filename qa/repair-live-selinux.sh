#!/usr/bin/env bash
# Repair Live squashfs labels using its own Fedora policy; do not alter kernel or payload.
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
# Run Fedora's policy utilities in the disposable build runner.
# Exclude embedded OCI storage contents: preserve the original installer payload.
sudo podman run --rm --privileged --security-opt label=disable \
  -v "$root:/tree:rw" registry.fedoraproject.org/fedora:45 \
  bash -euc '
    dnf -y install policycoreutils
    ctx=/tree/etc/selinux/targeted/contexts/files/file_contexts
    setfiles -F -r /tree -e /tree/var/lib/containers/storage "$ctx" /tree
    # Apply the policy context to the excluded directory itself, if present.
    if test -d /tree/var/lib/containers/storage; then
      label=$(matchpathcon -n -f "$ctx" /var/lib/containers/storage)
      chcon "$label" /tree/var/lib/containers/storage
    fi
  ' 2>&1 | tee reports/relabel.txt
# Recompress preserving the xattrs, owner IDs, modes and hardlinks.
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
}
for path, want in expected.items():
    value=os.getxattr(root+path, "security.selinux").decode().strip("\x00")
    print(path, value)
    if value.split(":")[2] != want:
        raise SystemExit(f"Unexpected label at {path}: {value}; expected {want}")
print("PASS: critical SELinux labels persisted in SquashFS")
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
