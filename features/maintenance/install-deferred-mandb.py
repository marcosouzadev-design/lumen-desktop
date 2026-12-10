#!/usr/bin/env python3
"""Image build only. Preserve Fedora's vendor service and its resource limits."""
import configparser, hashlib, pathlib, subprocess, os
SERVICE = "fedora-atomic-desktop-mandb-update.service"
TIMER = "lumen-deferred-mandb.timer"

def install(root):
    vendor = root / "usr/lib/systemd/system" / SERVICE
    assert vendor.is_file() and not vendor.is_symlink()
    original = vendor.read_bytes()
    c = configparser.ConfigParser(interpolation=None)
    c.read_string(original.decode())
    assert c["Service"]["Type"] == "oneshot"
    assert c["Service"]["RemainAfterExit"] == "yes"
    assert c["Service"]["ExecStart"] == "mandb -q"
    assert c["Service"]["Nice"] == "19"
    assert c["Service"]["IOWeight"] == "10"
    assert c["Unit"]["ConditionPathIsReadWrite"] == "/var"
    assert c["Unit"]["ConditionPathIsMountPoint"] == "/sysroot"
    assert c["Install"]["WantedBy"] == "multi-user.target"
    timer = root / "usr/lib/systemd/system" / TIMER
    assert timer.is_file()
    config = configparser.ConfigParser(interpolation=None)
    config.read_string(timer.read_text())
    assert config["Timer"]["Unit"] == SERVICE
    assert config["Timer"]["OnActiveSec"] == "60s"
    assert "OnBootSec" not in config["Timer"]
    assert config["Unit"]["DefaultDependencies"] == "no"
    assert config["Unit"]["After"] == "graphical.target"
    assert config["Unit"]["Before"] == config["Unit"]["Conflicts"] == "shutdown.target"
    assert config["Install"]["WantedBy"] == "graphical.target"
    assert config["Unit"]["ConditionKernelCommandLine"] == "!rd.live.image"
    def ctl(*args, check=True):
        return subprocess.run(["systemctl","--root="+str(root),*args],text=True,capture_output=True,check=check)
    assert ctl("is-enabled", SERVICE).stdout.strip() == "enabled"
    ctl("disable", SERVICE)
    ctl("enable", TIMER)
    assert ctl("is-enabled", SERVICE, check=False).stdout.strip() == "disabled"
    assert ctl("is-enabled", TIMER).stdout.strip() == "enabled"
    assert vendor.read_bytes() == original
    proof = root / "usr/share/lumen/maintenance"
    proof.mkdir(parents=True, exist_ok=True)
    (proof / "mandb-vendor.sha256").write_text(hashlib.sha256(original).hexdigest()+"\n")
    print("LUMEN_MANDB_BUILD=pass", flush=True)

if __name__ == "__main__":
    assert os.geteuid() == 0
    assert not pathlib.Path("/run/ostree-booted").exists()
    assert "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split()
    install(pathlib.Path("/"))
