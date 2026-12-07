#!/usr/bin/env bash
# Apply only to an explicitly supplied disposable extracted Live root.
set -euo pipefail
[[ $# == 1 ]]
root=$(realpath "$1")
[[ "$root" != / && -f "$root/etc/selinux/targeted/contexts/files/file_contexts" && -f "$root/usr/lib/systemd/systemd" ]]
mkdir -p reports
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
