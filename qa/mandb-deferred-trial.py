#!/usr/bin/env python3
"""QA-only trial: run the unchanged vendor manual index task after boot."""
import configparser
import hashlib
import os
import pathlib
import subprocess
import shlex
import sys
import time

SERVICE = "fedora-atomic-desktop-mandb-update.service"
TIMER = "lumen-qa-deferred-mandb.timer"
TIMER_TEXT = """[Unit]
Description=QA only: defer Fedora manual index maintenance
ConditionKernelCommandLine=!rd.live.image

[Timer]
OnBootSec=60s
AccuracySec=1s
Unit=fedora-atomic-desktop-mandb-update.service

[Install]
WantedBy=timers.target
"""

# Identical to the next product timer; QA tests compare both files.
GRAPHICAL_TIMER_TEXT = "[Unit]\nDescription=Lumen: manual index maintenance after graphical startup\nDefaultDependencies=no\nAfter=graphical.target\nBefore=shutdown.target\nConflicts=shutdown.target\nConditionKernelCommandLine=!rd.live.image\n\n[Timer]\nOnActiveSec=60s\nAccuracySec=1s\nUnit=fedora-atomic-desktop-mandb-update.service\n\n[Install]\nWantedBy=graphical.target\n"
LEGACY_PRODUCT_TIMER_TEXT = "[Unit]\nDescription=Lumen: manual index maintenance after boot\nConditionKernelCommandLine=!rd.live.image\n\n[Timer]\nOnBootSec=60s\nAccuracySec=1s\nUnit=fedora-atomic-desktop-mandb-update.service\n\n[Install]\nWantedBy=timers.target\n"
PRODUCT_TIMER = "lumen-deferred-mandb.timer"

def vendor(root):
    path = root / "usr/lib/systemd/system" / SERVICE
    assert path.is_file() and not path.is_symlink(), path
    c = configparser.ConfigParser(interpolation=None)
    c.read_string(path.read_text())
    assert c["Service"]["Type"] == "oneshot"
    assert c["Service"]["RemainAfterExit"] == "yes"
    assert c["Service"]["ExecStart"] == "mandb -q"
    assert c["Install"]["WantedBy"] == "multi-user.target"
    assert c["Unit"]["ConditionPathIsReadWrite"] == "/var"
    assert c["Unit"]["ConditionPathIsMountPoint"] == "/sysroot"
    return hashlib.sha256(path.read_bytes()).hexdigest()

def ctl(root, *args, check=True):
    return subprocess.run(["systemctl", "--root=" + str(root), *args],
                          text=True, capture_output=True, check=check)

def configure(root):
    digest = vendor(root)
    qa = root / "etc/lumen-qa"
    assert (qa / "first-boot.sh").is_file()
    unit = root / "etc/systemd/system" / TIMER
    assert not unit.exists() and not unit.is_symlink()
    assert ctl(root, "is-enabled", SERVICE).stdout.strip() == "enabled"
    # No mask, no replacement of vendor executable or service. Move activation
    # only; the same service runs once per boot through the timer.
    ctl(root, "disable", SERVICE)
    assert ctl(root, "is-enabled", SERVICE, check=False).stdout.strip() == "disabled"
    unit.write_text(TIMER_TEXT)
    unit.chmod(0o644)
    ctl(root, "enable", TIMER)
    assert ctl(root, "is-enabled", TIMER).stdout.strip() == "enabled"
    assert vendor(root) == digest
    (qa / "mandb-vendor.sha256").write_text(digest + "\n")
    print("QA_MANDB_DEFER_CONFIG=pass", flush=True)

def configure_graphical_trial(root):
    """Apply the exact next timer in a disposable installed Beta6 disk only."""
    assert (root / "etc/lumen-qa/first-boot.sh").is_file()
    assert vendor(root) == (root / "usr/share/lumen/maintenance/mandb-vendor.sha256").read_text().strip()
    unit = root / "usr/lib/systemd/system" / PRODUCT_TIMER
    assert unit.read_text() == LEGACY_PRODUCT_TIMER_TEXT
    override = root / "etc/systemd/system" / PRODUCT_TIMER
    assert not override.exists() and not override.is_symlink()
    assert ctl(root, "is-enabled", PRODUCT_TIMER).stdout.strip() == "enabled"
    assert ctl(root, "is-enabled", SERVICE, check=False).stdout.strip() == "disabled"
    ctl(root, "disable", PRODUCT_TIMER)
    override.write_text(GRAPHICAL_TIMER_TEXT)
    override.chmod(0o644)
    ctl(root, "enable", PRODUCT_TIMER)
    assert (root / "etc/systemd/system/graphical.target.wants" / PRODUCT_TIMER).is_symlink()
    assert not (root / "etc/systemd/system/timers.target.wants" / PRODUCT_TIMER).is_symlink()
    assert unit.read_text() == LEGACY_PRODUCT_TIMER_TEXT
    assert vendor(root) == (root / "usr/share/lumen/maintenance/mandb-vendor.sha256").read_text().strip()
    print("QA_GRAPHICAL_TIMER_CONFIG=pass", flush=True)

def monotonic_us(unit, interface, prop, run=subprocess.check_output):
    """Read D-Bus uint64 directly; systemctl show formats time values."""
    bus = "org.freedesktop.systemd1"
    reply = shlex.split(run(["busctl", "--system", "call", bus,
                            "/org/freedesktop/systemd1", bus + ".Manager",
                            "GetUnit", "s", unit], text=True))
    assert len(reply) == 2 and reply[0] == "o" and reply[1].startswith("/org/freedesktop/systemd1/unit/"), reply
    raw = shlex.split(run(["busctl", "--system", "get-property", bus,
                          reply[1], bus + "." + interface, prop], text=True))
    assert len(raw) == 2 and raw[0] == "t" and raw[1].isascii() and raw[1].isdigit(), (unit, prop, raw)
    value = int(raw[1])
    assert 0 < value < 2**64, (unit, prop, value)
    print(f"QA_MANDB_TIMESTAMP {unit} {prop} {value}", flush=True)
    return value

def verify(product=False, encrypted=False, graphical_trial=False):
    root = pathlib.Path("/")
    assert os.geteuid() == 0
    if encrypted:
        assert product and (root / "etc/lumen-qa/first-boot.sh").is_file()
        assert not (root / "etc/lumen-qa/session-fixture-ready").exists()
    else:
        assert (root / "etc/lumen-qa/session-fixture-ready").is_file()
    assert "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split()
    timer = "lumen-deferred-mandb.timer" if product else TIMER
    proof = "usr/share/lumen/maintenance/mandb-vendor.sha256" if product else "etc/lumen-qa/mandb-vendor.sha256"
    assert vendor(root) == (root / proof).read_text().strip()
    if product:
        assert not (root / "etc/systemd/system" / TIMER).exists()
        assert not (root / "etc/lumen-qa/mandb-vendor.sha256").exists()
    def show(unit, prop):
        return subprocess.check_output(["systemctl", "show", unit, "-p", prop, "--value"], text=True).strip()
    assert subprocess.check_output(["systemctl", "is-enabled", timer], text=True).strip() == "enabled"
    assert subprocess.run(["systemctl", "is-enabled", SERVICE], capture_output=True, text=True).stdout.strip() == "disabled"
    assert "multi-user.target" not in show(SERVICE, "Before").split()
    assert "graphical.target" not in show(SERVICE, "Before").split()
    graphical_timer = False
    if product:
        fragment = pathlib.Path(show(timer, "FragmentPath"))
        expected = root / ("etc/systemd/system" if graphical_trial else "usr/lib/systemd/system") / PRODUCT_TIMER
        assert fragment == expected, (fragment, expected)
        contents = fragment.read_text()
        if graphical_trial:
            assert contents == GRAPHICAL_TIMER_TEXT
            assert (root / "usr/lib/systemd/system" / PRODUCT_TIMER).read_text() == LEGACY_PRODUCT_TIMER_TEXT
        graphical_timer = contents == GRAPHICAL_TIMER_TEXT
        assert graphical_timer or (not graphical_trial and contents == LEGACY_PRODUCT_TIMER_TEXT)
        if graphical_timer:
            assert "graphical.target" in show(timer, "After").split()
            assert "timers.target" not in show(timer, "Before").split()
            # A delayed unlock may leave less than 60 seconds before the QA
            # collector starts. Wait for the real service; never start it here.
            deadline = time.monotonic() + 150
            while show(SERVICE, "ActiveState") != "active":
                assert show(SERVICE, "ActiveState") != "failed"
                assert time.monotonic() < deadline, "Scheduled maintenance did not finish"
                time.sleep(2)
    trigger = monotonic_us(timer, "Timer", "LastTriggerUSecMonotonic")
    assert show(SERVICE, "Result") == "success"
    assert show(SERVICE, "ActiveState") == "active" and show(SERVICE, "SubState") == "exited"
    assert show(SERVICE, "ExecMainStatus") == "0"
    graphical = monotonic_us("graphical.target", "Unit", "ActiveEnterTimestampMonotonic")
    start = monotonic_us(SERVICE, "Service", "ExecMainStartTimestampMonotonic")
    assert 0 < graphical < trigger <= start, (graphical, trigger, start)
    if graphical_timer:
        activation = monotonic_us(timer, "Unit", "ActiveEnterTimestampMonotonic")
        assert graphical <= activation < trigger
        assert trigger - activation >= 59000000, (activation, trigger)
        print("QA_GRAPHICAL_TIMER_RUNTIME=pass", flush=True)
    print(f"QA_MANDB_GRAPHICAL_US={graphical}", flush=True)
    print(f"QA_MANDB_START_US={start}", flush=True)
    subprocess.run(["whatis", "man"], check=True, timeout=20)
    print("LUMEN_MANDB_PRODUCT_RUNTIME=pass" if product else "QA_MANDB_DEFER_RUNTIME=pass", flush=True)

if __name__ == "__main__":
    assert os.geteuid() == 0
    assert len(sys.argv) == 2
    if sys.argv[1] == "configure":
        # This entry point is only embedded in the private Kickstart post.
        assert (pathlib.Path("/etc/lumen-qa/first-boot.sh")).is_file()
        assert "rd.live.image" in pathlib.Path("/proc/cmdline").read_text().split()
        configure(pathlib.Path("/"))
        subprocess.run(["restorecon", "-v", "/etc/systemd/system/" + TIMER,
                        "/etc/lumen-qa/mandb-vendor.sha256"], check=True)
    elif sys.argv[1] == "verify":
        verify()
    elif sys.argv[1] == "verify-product":
        verify(product=True)
    elif sys.argv[1] == "verify-product-encrypted":
        verify(product=True, encrypted=True)
    elif sys.argv[1] == "configure-graphical-trial":
        assert "rd.live.image" in pathlib.Path("/proc/cmdline").read_text().split()
        configure_graphical_trial(pathlib.Path("/"))
        subprocess.run(["restorecon", "-v", "/etc/systemd/system/" + PRODUCT_TIMER], check=True)
    elif sys.argv[1] == "verify-graphical-trial":
        verify(product=True, encrypted=True, graphical_trial=True)
    else:
        raise SystemExit("Unknown QA operation")
