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
for mode in enforcing permissive; do
  value=1
  [[ "$mode" != permissive ]] || value=0
  cmdline="$base enforcing=$value audit=1 rd.plymouth=0 console=tty0 console=ttyS0,115200 systemd.log_target=console systemd.log_level=info"
  printf '%s\n' "$cmdline" > "$out/$mode-cmdline.txt"
  rc=0
  timeout --kill-after=10s 240s qemu-system-x86_64 -machine q35 -accel kvm -cpu host -smp 4 -m 6144 \
    -kernel "$work/vmlinuz" -initrd "$work/initrd.img" -append "$cmdline" \
    -cdrom "$iso" -nic none -display none -serial "file:$out/$mode-serial.log" -no-reboot \
    >"$out/$mode-qemu.log" 2>&1 || rc=$?
  printf 'QEMU exit status: %s (124 = diagnostic capture window elapsed)\n' "$rc" | tee "$out/$mode-status.txt"
  if [[ -f "$out/$mode-serial.log" ]]; then
    grep -Ei 'avc:|SELinux|switch.root|MAC support|Freezing execution|graphical.target|graphical interface|display manager' "$out/$mode-serial.log" > "$out/$mode-summary.txt" || true
    tail -n 70 "$out/$mode-summary.txt"
  else
    echo "No serial evidence: $mode"
  fi
done
echo 'DIAGNOSTIC ONLY: no firmware, runtime security or release approval.' | tee "$out/status.txt"
test -s "$out/enforcing-serial.log"
test -s "$out/permissive-serial.log"
