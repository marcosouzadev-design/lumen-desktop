#!/usr/bin/env python3
import pathlib, tempfile, importlib.util, sys, shutil, subprocess
root=pathlib.Path(sys.argv[1])
here=pathlib.Path(__file__).resolve().parent.parent/"features/maintenance"
spec=importlib.util.spec_from_file_location("maintenance",root/"install-deferred-mandb.py")
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
assert (root/"overlay/usr/lib/systemd/system"/m.TIMER).read_bytes()==(here/m.TIMER).read_bytes()
assert (root/"overlay/usr/lib/systemd/system-preset/00-lumen-maintenance.preset").read_text()==f"# Keep the vendor maintenance service available, but schedule it via the timer.\ndisable {m.SERVICE}\nenable {m.TIMER}\n"
assert "RUN python3 /tmp/lumen-deferred-mandb.py && rm /tmp/lumen-deferred-mandb.py && bootc container lint" in (root/"Containerfile").read_text()
sample="""[Unit]
ConditionPathIsReadWrite=/var
ConditionPathIsMountPoint=/sysroot
After=local-fs.target
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=mandb -q
Nice=19
IOWeight=10
[Install]
WantedBy=multi-user.target
"""
for valid in (True,False):
    with tempfile.TemporaryDirectory() as td:
        r=pathlib.Path(td)
        units=r/"usr/lib/systemd/system"
        units.mkdir(parents=True)
        content=sample if valid else sample.replace("Nice=19","Nice=0")
        (units/m.SERVICE).write_text(content)
        shutil.copyfile(here/m.TIMER, units/m.TIMER)
        wants=r/"etc/systemd/system/multi-user.target.wants"
        wants.mkdir(parents=True)
        (wants/m.SERVICE).symlink_to("/usr/lib/systemd/system/"+m.SERVICE)
        if not valid:
            try:
                m.install(r)
            except AssertionError:
                pass
            else:
                raise AssertionError("Changed vendor resource limits accepted")
            assert (wants/m.SERVICE).is_symlink()
        else:
            m.install(r)
            assert not (wants/m.SERVICE).is_symlink()
            assert (r/"etc/systemd/system/graphical.target.wants"/m.TIMER).is_symlink()
            assert (units/m.SERVICE).read_text()==sample
            assert not (r/"etc/systemd/system"/m.SERVICE).is_symlink()
            # Reapply a preset to the exact pair, never a system-wide preset-all.
            presets=r/"usr/lib/systemd/system-preset"
            presets.mkdir()
            shutil.copyfile(here/"00-lumen-maintenance.preset",presets/"00-lumen-maintenance.preset")
            subprocess.run(["systemctl","--root="+str(r),"preset",m.SERVICE,m.TIMER],check=True)
            assert not (wants/m.SERVICE).is_symlink()
            assert (r/"etc/systemd/system/graphical.target.wants"/m.TIMER).is_symlink()
print("LUMEN_MANDB_PRODUCT_SOURCE_TEST=pass (2 scenarios)")
