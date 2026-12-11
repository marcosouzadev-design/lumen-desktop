#!/bin/bash
# Read-only, unprivileged physical hardware triage. No uploads or disk operations.
set -u
export LC_ALL=C
if [[ "$(id -u)" == 0 ]]; then echo 'Run as the regular desktop user, without sudo.' >&2; exit 2; fi
if ! grep -qw rd.live.image /proc/cmdline; then
    echo 'This diagnostic is intended for a Lumen Live session.' >&2
    exit 2
fi
section() { printf '\n=== %s ===\n' "$1"; }
run() {
    if command -v "$1" >/dev/null 2>&1; then
        timeout 15 "$@" 2>&1 || printf '[unavailable or failed: %s]\n' "$1"
    else printf '[not installed: %s]\n' "$1"; fi
}
section 'System and firmware'
uname -srmo
printf 'Session type: %s\n' "${XDG_SESSION_TYPE:-unknown}"
if [[ -d /sys/firmware/efi ]]; then echo 'Firmware: UEFI'; else echo 'Firmware: BIOS/legacy'; fi
run mokutil --sb-state
run getenforce
run systemctl is-active firewalld
section 'CPU and GPU (no serial numbers)'
lscpu | grep -E '^(Architecture|CPU\(s\)|Model name|Virtualization):' || true
if command -v lspci >/dev/null 2>&1; then
    lspci -nnk | awk '/VGA compatible controller|3D controller|Display controller/{show=1;print;next} /^[^[:space:]]/{show=0} show&&/Kernel driver in use|Kernel modules/{print}'
fi
section 'Graphics renderer'
if command -v glxinfo >/dev/null 2>&1; then
    timeout 15 glxinfo -B 2>/dev/null | grep -E 'direct rendering|OpenGL vendor string|OpenGL renderer string|OpenGL version string|Accelerated:' || true
else
    echo 'glxinfo unavailable; no packages installed by this diagnostic.'
fi
qdbus=$(command -v qdbus6 || command -v qdbus-qt6 || true)
if [[ -z "$qdbus" && -x /usr/lib64/qt6/bin/qdbus ]]; then qdbus=/usr/lib64/qt6/bin/qdbus; fi
if [[ -n "$qdbus" ]]; then
    timeout 15 "$qdbus" org.kde.KWin /KWin org.kde.KWin.supportInformation 2>/dev/null | grep -Ei 'OpenGL (vendor|renderer|version) string|Compositing Type|Platform interface|Driver:|Graphics platform' || true
fi
section 'Boot diagnostics (Live, not installed target)'
run systemd-analyze time
section 'Memory snapshots (Live, not installed target)'
for n in 1 2 3; do
    awk -v n="$n" '/^MemTotal:/{t=$2}/^MemAvailable:/{a=$2}END{if(t>0&&a>0&&a<=t)printf "sample_%d_used_KiB=%d total_KiB=%d\n",n,t-a,t;else exit 1}' /proc/meminfo
    [[ "$n" == 3 ]] || sleep 5
done
section 'Read-only device availability'
if command -v nmcli >/dev/null 2>&1; then run nmcli -f TYPE,STATE device status; fi
if command -v wpctl >/dev/null 2>&1; then
    # Do not list device names or applications. Only record default endpoints.
    run wpctl get-volume @DEFAULT_AUDIO_SINK@
    run wpctl get-volume @DEFAULT_AUDIO_SOURCE@
fi
echo 'Manual checks still required: Wi-Fi connection, audio, touchpad, suspend/resume and visual review.'
echo 'Live results are not equivalent to installed RAM or boot measurements.'
echo 'No disk partitions, packages, security configuration or network connections were changed.'
