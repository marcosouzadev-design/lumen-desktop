#!/usr/bin/env python3
"""Diagnostic only: installed QA disk, close just the QA user's welcome app."""
import os, pathlib, subprocess, time, statistics, pwd
from collections import defaultdict

def memory_used(text):
    fields = {}
    for line in text.splitlines():
        if line.startswith(("MemTotal:", "MemAvailable:")):
            name, val, unit = line.split()
            assert unit == "kB"
            fields[name] = int(val)
    total, available = fields["MemTotal:"], fields["MemAvailable:"]
    assert 0 < available <= total
    return total - available

def profile():
    assert os.geteuid() == 0
    assert pathlib.Path("/etc/lumen-qa/session-fixture-ready").is_file()
    assert "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split()
    uid = pwd.getpwnam("lumenqa").pw_uid
    assert uid > 0
    def welcome_running():
        result = subprocess.run(["pgrep", "-u", str(uid), "-x", "plasma-welcome"], capture_output=True)
        assert result.returncode in (0, 1)
        return result.returncode == 0
    if welcome_running():
        subprocess.run(["runuser", "-u", "lumenqa", "--", "pkill", "-TERM", "-u", str(uid), "-x", "plasma-welcome"], check=True)
        for _ in range(20):
            if not welcome_running():
                break
            time.sleep(1)
        assert not welcome_running(), "Welcome did not exit"
        print("QA_WELCOME_CLOSED=term-test-only", flush=True)
    else:
        print("QA_WELCOME_CLOSED=already-absent", flush=True)
    time.sleep(30)
    if pathlib.Path("/etc/lumen-qa/software-shell-trial").exists():
        pid=int(subprocess.check_output(["pgrep","-u",str(uid),"-x","plasmashell"],text=True).strip())
        env=(pathlib.Path("/proc")/str(pid)/"environ").read_bytes().split(b"\0")
        assert b"QT_QUICK_BACKEND=software" in env, "QA shell environment not applied"
        print("QA_SOFTWARE_SHELL_ENV=verified",flush=True)
    if pathlib.Path("/etc/lumen-qa/allocator-trial").exists():
        for name in ("plasmashell","kwin_wayland"):
            pid=int(subprocess.check_output(["pgrep","-u",str(uid),"-x",name],text=True).strip())
            env=(pathlib.Path("/proc")/str(pid)/"environ").read_bytes().split(b"\0")
            assert b"MALLOC_ARENA_MAX=2" in env and b"LP_NUM_THREADS=2" in env, name
        print("QA_ALLOCATOR_TRIAL_ENV=verified",flush=True)
    samples=[]
    for i in range(3):
        assert not welcome_running(), "Welcome restarted during measurement"
        used=memory_used(pathlib.Path("/proc/meminfo").read_text())
        samples.append(used)
        print(f"QA_IDLE_SAMPLE_{i+1}_KIB={used}",flush=True)
        pss=defaultdict(int)
        count=0
        for proc in pathlib.Path("/proc").iterdir():
            if not proc.name.isdigit():
                continue
            try:
                name=(proc/"comm").read_text().strip()
                lines=(proc/"smaps_rollup").read_text().splitlines()
                value=next(int(x.split()[1]) for x in lines if x.startswith("Pss:"))
                pss[name]+=value
                count+=1
            except (OSError, StopIteration, ValueError):
                continue
        print(f"QA_PSS_PROCESSES_READ={count}",flush=True)
        for name,kib in sorted(pss.items(),key=lambda pair:pair[1],reverse=True)[:20]:
            print(f"QA_PSS_KIB {name} {kib}",flush=True)
        if i<2:
            time.sleep(15)
    median=int(statistics.median(samples))
    print(f"QA_IDLE_MEDIAN_KIB={median}",flush=True)
    print("QA_RAM_TARGET_DECIMAL_GB="+("pass" if median*1024<1000000000 else "not-met"),flush=True)
    # Read-only diagnostics after sampling: never stop or disable services.
    print("QA_PERFORMANCE_DIAGNOSTICS_BEGIN", flush=True)
    def capture(args):
        print("QA_DIAGNOSTIC_COMMAND=" + " ".join(args), flush=True)
        try:
            p = subprocess.run(args, text=True, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, timeout=20)
            print(p.stdout[-16000:], flush=True)
            print("QA_DIAGNOSTIC_RC=" + str(p.returncode), flush=True)
        except (OSError, subprocess.TimeoutExpired) as e:
            print("QA_DIAGNOSTIC_UNAVAILABLE=" + str(e), flush=True)
    unit = "fedora-atomic-desktop-mandb-update.service"
    capture(["systemctl", "cat", unit])
    capture(["systemctl", "show", unit, "-p", "Before", "-p", "After",
             "-p", "Wants", "-p", "Requires", "-p", "ExecStart", "-p", "Result"])
    capture(["systemctl", "list-dependencies", "--reverse", unit, "--no-pager"])
    capture(["systemd-analyze", "blame", "--no-pager"])
    env = ["runuser", "-u", "lumenqa", "--", "env",
           f"XDG_RUNTIME_DIR=/run/user/{uid}",
           f"DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/{uid}/bus"]
    capture(env + ["systemctl", "--user", "list-units", "--type=service", "--no-pager"])
    # Read-only investigation of the owner-reported Live failures on an
    # isolated installed QA guest. Do not create grubenv, change boot flags,
    # restart units, reset-failed, or disclose unrelated journal lines.
    print("QA_SESSION_UNIT_DIAGNOSTICS_BEGIN", flush=True)
    for name in ("grub-boot-success.service", "plasma-ksplash.service"):
        capture(env + ["systemctl", "--user", "show", name,
                       "-p", "ActiveState", "-p", "SubState", "-p", "Result",
                       "-p", "ExecMainCode", "-p", "ExecMainStatus", "-p", "FragmentPath"])
        capture(env + ["systemctl", "--user", "cat", name])
        capture(["journalctl", "-b", "--no-pager", "-n", "60",
                 "_UID="+str(uid), "_SYSTEMD_USER_UNIT="+name])
    capture(env + ["systemctl", "--user", "show", "grub-boot-success.timer",
                   "-p", "ActiveState", "-p", "LastTriggerUSec", "-p", "NextElapseUSecMonotonic"])
    capture(["findmnt", "--target", "/boot", "-o", "TARGET,FSTYPE,OPTIONS"])
    capture(["ls", "-ld", "/boot", "/boot/grub2", "/boot/grub2/grubenv",
             "/usr/sbin/grub2-set-bootflag"])
    capture(["readlink", "-e", "/boot/grub2/grubenv"])
    capture(["stat", "-Lc", "%n %F uid=%u gid=%g mode=%a size=%s", "/boot/grub2/grubenv"])
    capture(["rpm", "-qf", "/usr/sbin/grub2-set-bootflag"])
    # R4 diagnostic evidence: observe the effective bootloader backend and the
    # actual critical-path units instead of masking a symptom. Read-only.
    capture(["bootupctl", "status"])
    capture(["grub2-editenv", "/boot/grub2/grubenv", "list"])
    capture(["find", "/boot/grub2", "/boot/efi/EFI", "-maxdepth", "6",
             "-type", "f", "-name", "*.cfg", "-print"])
    capture(["find", "/boot/grub2", "/boot/efi/EFI", "-maxdepth", "6",
             "-type", "f", "-name", "*.cfg", "-exec", "grep", "-IlE",
             "boot_success|boot_indeterminate|menu_auto_hide|load_env|save_env|source|configfile", "{}", "+"])
    print("QA_SESSION_UNIT_DIAGNOSTICS_END", flush=True)
    print("QA_R4_CRITICAL_PATH_DIAGNOSTICS_BEGIN", flush=True)
    for name in ("ldconfig.service", "remote-fs.target", "remote-fs-pre.target", "nfs-client.target"):
        capture(["systemctl", "cat", name])
        capture(["systemctl", "show", name, "-p", "ActiveState", "-p", "Result",
                 "-p", "ConditionResult", "-p", "Conditions", "-p", "Before",
                 "-p", "After", "-p", "Wants", "-p", "Requires", "-p", "ExecStart"])
    capture(["systemd-analyze", "critical-chain", "graphical.target", "remote-fs.target"])
    capture(["journalctl", "-b", "-u", "ldconfig.service", "-u", "remote-fs.target",
             "-u", "nfs-client.target", "--no-pager", "-n", "80"])
    capture(["stat", "-c", "%n %y", "/usr", "/etc/.updated", "/var/.updated", "/etc/ld.so.cache"])
    capture(["findmnt", "-t", "nfs,nfs4,cifs", "-o", "TARGET,FSTYPE,OPTIONS"])
    print("QA_R4_CRITICAL_PATH_DIAGNOSTICS_END", flush=True)
    import shutil
    qdbus = shutil.which("qdbus6") or shutil.which("qdbus-qt6") or "/usr/lib64/qt6/bin/qdbus"
    capture(env + [qdbus, "org.kde.KWin", "/KWin", "org.kde.KWin.supportInformation"])
    for proc in pathlib.Path("/proc").iterdir():
        if not proc.name.isdigit():
            continue
        try:
            name = (proc / "comm").read_text().strip()
            if name not in ("plasmashell", "kwin_wayland", "plasma-keyboard"):
                continue
            print(f"QA_MEMORY_DETAIL={name} pid={proc.name}", flush=True)
            print((proc / "smaps_rollup").read_text(), flush=True)
            print("QA_PROCESS_CGROUP=" + (proc / "cgroup").read_text(), flush=True)
        except OSError:
            continue
    print("QA_PERFORMANCE_DIAGNOSTICS_END", flush=True)
    print("QA_IDLE_PROFILE=pass; diagnostic not a RAM target pass",flush=True)

if __name__ == "__main__":
    profile()
