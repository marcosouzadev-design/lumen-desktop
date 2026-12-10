#!/usr/bin/env python3
import hashlib, importlib.util, pathlib, tempfile
here=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("mandb",here/"mandb-deferred-trial.py")
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
assert (here.parent/"features/maintenance"/m.PRODUCT_TIMER).read_text()==m.GRAPHICAL_TIMER_TEXT
vendor="""[Unit]
ConditionPathIsReadWrite=/var
ConditionPathIsMountPoint=/sysroot
After=local-fs.target
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=mandb -q
[Install]
WantedBy=multi-user.target
"""
for valid in (True,False):
    with tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td)
        units=root/"usr/lib/systemd/system"
        units.mkdir(parents=True)
        (units/m.SERVICE).write_text(vendor)
        (units/m.PRODUCT_TIMER).write_text(m.LEGACY_PRODUCT_TIMER_TEXT if valid else "unexpected")
        proof=root/"usr/share/lumen/maintenance"
        proof.mkdir(parents=True)
        (proof/"mandb-vendor.sha256").write_text(hashlib.sha256(vendor.encode()).hexdigest()+"\n")
        qa=root/"etc/lumen-qa"
        qa.mkdir(parents=True)
        (qa/"first-boot.sh").touch()
        wants=root/"etc/systemd/system/timers.target.wants"
        wants.mkdir(parents=True)
        (wants/m.PRODUCT_TIMER).symlink_to("/usr/lib/systemd/system/"+m.PRODUCT_TIMER)
        if valid:
            m.configure_graphical_trial(root)
            assert (root/"etc/systemd/system"/m.PRODUCT_TIMER).read_text()==m.GRAPHICAL_TIMER_TEXT
            assert (root/"etc/systemd/system/graphical.target.wants"/m.PRODUCT_TIMER).is_symlink()
            assert not (wants/m.PRODUCT_TIMER).is_symlink()
            assert (units/m.PRODUCT_TIMER).read_text()==m.LEGACY_PRODUCT_TIMER_TEXT
        else:
            try: m.configure_graphical_trial(root)
            except AssertionError: pass
            else: raise AssertionError("unknown unit accepted")
            assert (wants/m.PRODUCT_TIMER).is_symlink()
print("QA_GRAPHICAL_TIMER_SOURCE=pass (2 scenarios)")
