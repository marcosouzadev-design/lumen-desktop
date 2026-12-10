#!/bin/bash
# Run only as the regular live user in the disposable Secure Boot VM.
set -Eeuo pipefail
dir=$(cd -- "$(dirname -- "$0")" && pwd)
report="$dir/REPORT.TXT"
exec >"$report" 2>&1
trap 'rc=$?; echo "GUI_QA_ERROR=$rc line=$LINENO"; sync; exit "$rc"' ERR
test "$(id -un)" = liveuser
test "$XDG_SESSION_TYPE" = wayland
grep -qw rd.live.image /proc/cmdline
if grep -Eq 'systemd[.]debug[-_]shell' /proc/cmdline; then echo GUI_DEBUG_SHELL_REFUSED; exit 1; fi
test "$(getenforce)" = Enforcing
test "$(systemctl is-active firewalld)" = active
mokutil --sb-state | grep -Fx 'SecureBoot enabled'
test -x /usr/bin/lumen-install
bash -n /usr/bin/lumen-install
grep -F 'kdialog --warningyesno' /usr/bin/lumen-install
rpm -q anaconda anaconda-live anaconda-webui
liveinst_path=$(command -v liveinst)
test -x "$liveinst_path"
if grep -Eq 'setenforce[[:space:]]+(0|Permissive)' "$liveinst_path"; then echo GUI_PERMISSIVE_TRANSITION_REFUSED; exit 1; fi
printf 'GUI_LIVE_LAUNCHER_TRIAL=applied\n'
grep -Fx 'exec liveinst --kickstart=/usr/share/anaconda/interactive-defaults.ks' /usr/bin/lumen-install
test "$(lsblk -dn -o SERIAL /dev/vda | xargs)" = LUMENGUIQA
sha256sum -c /usr/share/lumen-installer/patched-modules.sha256
echo GUI_QA_BASELINE=pass
sync
warning_running() {
    ps -u "$(id -u)" -o args= | grep -E '(^|/)(kdialog)( |$).*--warningyesno' >/dev/null
}
anaconda_running() {
    python3 - <<'PY'
import pathlib, sys
for p in pathlib.Path("/proc").glob("[0-9]*"):
    try:
        if p.stat().st_uid != 0: continue
        args=(p/"cmdline").read_bytes().decode(errors="replace").split("\0")
        if "--liveinst" in args and "--graphical" in args and "--kickstart=/usr/share/anaconda/interactive-defaults.ks" in args and any(pathlib.Path(x).name=="anaconda" for x in args[:3]) and pathlib.Path(args[0]).name not in ("sudo","pkexec"):
            print("GUI_ANACONDA_PROCESS",p.name,args[:8],flush=True)
            sys.exit(0)
    except (OSError, IndexError): pass
sys.exit(1)
PY
}
wait_warning() {
    for i in $(seq 1 60); do
        if warning_running; then return 0; fi
        sleep 1
    done
    return 1
}
if anaconda_running; then echo GUI_UNEXPECTED_ANACONDA; exit 1; fi
/usr/bin/lumen-install &
first=$!
wait_warning
echo GUI_WARNING_FIRST=observed
sync
# Host supplies Escape on the real warning dialog.
for i in $(seq 1 50); do
    kill -0 "$first" 2>/dev/null || break
    sleep 1
done
if kill -0 "$first" 2>/dev/null; then echo GUI_CANCEL_TIMEOUT; exit 1; fi
wait "$first" || true
sleep 5
if anaconda_running; then echo GUI_UNEXPECTED_ANACONDA; exit 1; fi
if warning_running; then echo GUI_WARNING_STILL_OPEN; exit 1; fi
echo GUI_CANCEL=pass
sync
/usr/bin/lumen-install &
second=$!
wait_warning
echo GUI_WARNING_SECOND=observed
sync
# Host supplies acceptance via keyboard; no installation confirmation is sent.
for i in $(seq 1 220); do
    if anaconda_running; then
        echo GUI_AUTHORIZED_LAUNCH=pass
        for j in $(seq 1 180); do
            test "$(getenforce)" = Enforcing
            if ! anaconda_running >/dev/null; then echo GUI_BACKEND_EXITED; exit 1; fi
            if test -f /run/anaconda/backend_ready && pgrep -f '^(/usr/bin/bash |/bin/bash )?/usr/libexec/anaconda/webui-desktop' >/dev/null; then
                echo GUI_WEBUI_BACKEND_READY=pass
                break
            fi
            sleep 1
        done
        test -f /run/anaconda/backend_ready
        sleep 5
        anaconda_running
        test "$(getenforce)" = Enforcing
        test "$(systemctl is-active firewalld)" = active
        ss -ltn
        echo GUI_ENFORCING_DURING=pass
        echo GUI_WEBUI_PROCESS=pass
        echo GUI_QA_END
        sync
        exit 0
    fi
    if ! kill -0 "$second" 2>/dev/null; then
        rc=0; wait "$second" || rc=$?
        echo "GUI_LAUNCH_EXITED rc=$rc"
        exit 1
    fi
    sleep 1
done
echo GUI_WEBUI_TIMEOUT
exit 1
