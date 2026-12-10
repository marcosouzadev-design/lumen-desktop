#!/usr/bin/env python3
import importlib.util
import pathlib
import tempfile

spec=importlib.util.spec_from_file_location("mandb", pathlib.Path(__file__).with_name("mandb-deferred-trial.py"))
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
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
def fixture(root, text):
    vendor=root/"usr/lib/systemd/system"
    vendor.mkdir(parents=True)
    (vendor/m.SERVICE).write_text(text)
    qa=root/"etc/lumen-qa"
    qa.mkdir(parents=True)
    (qa/"first-boot.sh").touch()
    (root/"etc/systemd/system/multi-user.target.wants").mkdir(parents=True)
    (root/"etc/systemd/system/multi-user.target.wants"/m.SERVICE).symlink_to("/usr/lib/systemd/system/"+m.SERVICE)
    return vendor/m.SERVICE
with tempfile.TemporaryDirectory() as tmp:
    root=pathlib.Path(tmp)
    unit=fixture(root,sample)
    m.configure(root)
    assert unit.read_text()==sample
    assert not (root/"etc/systemd/system/multi-user.target.wants"/m.SERVICE).is_symlink()
    assert (root/"etc/systemd/system/timers.target.wants"/m.TIMER).is_symlink()
    assert "OnBootSec=60s" in (root/"etc/systemd/system"/m.TIMER).read_text()
    assert not (root/"etc/systemd/system"/m.SERVICE).is_symlink()
with tempfile.TemporaryDirectory() as tmp:
    root=pathlib.Path(tmp)
    fixture(root,sample.replace("mandb -q","unexpected-command"))
    try:
        m.configure(root)
    except AssertionError:
        pass
    else:
        raise AssertionError("Unexpected vendor unit accepted")
    assert (root/"etc/systemd/system/multi-user.target.wants"/m.SERVICE).is_symlink()
    assert not (root/"etc/systemd/system"/m.TIMER).exists()
def mock_bus(raw):
    calls=[]
    def run(args, *, text):
        calls.append(args)
        assert text is True and args[:2]==["busctl","--system"]
        if args[2]=="call":
            assert args[-3:]==["GetUnit","s",m.TIMER]
            return 'o "/org/freedesktop/systemd1/unit/lumen_2etimer"\n'
        assert args[2]=="get-property" and args[-2:]==["org.freedesktop.systemd1.Timer","LastTriggerUSecMonotonic"]
        return raw
    return run,calls
run,calls=mock_bus("t 61234567\n")
assert m.monotonic_us(m.TIMER,"Timer","LastTriggerUSecMonotonic",run)==61234567
assert len(calls)==2
for bad in ("t 0\n","s 61s\n","t 1min 1s\n"):
    run,_=mock_bus(bad)
    try:
        m.monotonic_us(m.TIMER,"Timer","LastTriggerUSecMonotonic",run)
    except AssertionError:
        pass
    else:
        raise AssertionError("Malformed or zero timestamp accepted")
print("QA_MANDB_DEFER_SOURCE=pass (6 scenarios)")

