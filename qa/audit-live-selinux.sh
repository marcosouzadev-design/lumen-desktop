#!/usr/bin/env bash
# Diagnostic only: direct kernel boot bypasses firmware and does not qualify an ISO.
# No disk, network, persistent installation or modifications to the ISO.
set -euo pipefail
[[ $# == 2 ]]
iso=$(realpath "$1")
out=$(realpath -m "$2")
mkdir -p "$out"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
xorriso -indev "$iso" -report_el_torito plain -report_system_area plain > "$out/iso-structure.txt" 2>&1
for f in vmlinuz initrd.img; do
  xorriso -osirrox on -indev "$iso" -extract "/images/pxeboot/$f" "$work/$f"
done
# Read actual bootloader configuration instead of guessing the kernel command line.
for cfg in /boot/grub2/grub.cfg /boot/grub/grub.cfg /EFI/BOOT/grub.cfg /isolinux/isolinux.cfg; do
  name=$(echo "$cfg" | tr '/' '_')
  xorriso -osirrox on -indev "$iso" -extract "$cfg" "$out/$name" 2>/dev/null || true
done
python3 - "$out" <<'PY'
import pathlib, re, sys, shlex
out=pathlib.Path(sys.argv[1])
for f in sorted(out.glob('*.cfg')):
    for line in f.read_text(errors='replace').splitlines():
        if not re.search(r'^\s*(linux|linuxefi|linux16|append)\s+', line):
            continue
        if 'rd.live.image' not in line or 'root=live:' not in line:
            continue
        args=shlex.split(line.strip())
        args=args[2:] if args[0]!='append' else args[1:]
        if any('$' in x for x in args if x.startswith('root=')):
            continue
        args=[x for x in args if x not in ('quiet','rhgb','splash','rd.live.check') and not x.startswith(('console=','enforcing=','selinux=','initrd=','audit=','systemd.log_level=','systemd.log_target=','rd.plymouth=')) and '$' not in x]
        (out/'kernel-args.txt').write_text(' '.join(args)+'\n')
        sys.exit(0)
raise SystemExit('No usable live kernel command line found; inspect extracted boot configs.')
PY
base=$(cat "$out/kernel-args.txt")
python3 qa/collect-live-avc.py "$iso" "$work/vmlinuz" "$work/initrd.img" "$base" "$out"
