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
    print(f"QA_IDLE_MEDIAN_KIB={int(statistics.median(samples))}",flush=True)
    print("QA_IDLE_PROFILE=pass; diagnostic not a RAM target pass",flush=True)

if __name__ == "__main__":
    profile()
