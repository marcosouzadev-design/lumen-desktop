#!/usr/bin/env python3
"""Run center dispatch against controlled backends. No real system operations."""
import os, pathlib, subprocess, tempfile, sys
app = pathlib.Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as td:
    root = pathlib.Path(td)
    bin = root / "bin"
    bin.mkdir()
    events = root / "events"
    def stub(name, text):
        p = bin / name
        p.write_text("#!/bin/sh\n" + text + "\n")
        p.chmod(0o755)
    stub("kdialog", """case "$1" in
--menu) printf '%s\\n' "$CHOICE";;
--title) printf 'report\\n' >> "$EVENTS"; cat "$4" >> "$EVENTS";;
--warningyesno) exit 1;;
esac""")
    stub("systemsettings", 'echo settings >> "$EVENTS"')
    stub("systemctl", 'echo "service listing"')
    stub("bootc", 'echo "bootc status fixture"; exit 7')
    stub("lumen-diagnostics", 'echo "security fixture"')
    stub("sudo", 'echo forbidden >> "$EVENTS"; exit 99')
    for choice, expected in [("settings","settings"),("services","service listing"),("updates","Código de retorno: 7"),("security","security fixture"),("","")]:
        events.unlink(missing_ok=True)
        result = subprocess.run([str(app)],env=dict(os.environ,PATH=str(bin)+":"+os.environ["PATH"],CHOICE=choice,EVENTS=str(events)),capture_output=True,text=True,timeout=10)
        assert result.returncode == 0, result.stderr
        output = events.read_text() if events.exists() else ""
        assert expected in output and "forbidden" not in output, (choice, output)
        if not choice: assert not output
print("LUMEN_CENTER_MOCK=pass (5 scenarios)")
