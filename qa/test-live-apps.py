#!/usr/bin/env python3
"""Run real installed Lumen scripts; intercept UI and external side effects only."""
import os, pathlib, subprocess, tempfile, sys
APP=pathlib.Path('/usr/bin')
def run(app,*args,env=None):
    result=subprocess.run([str(APP/app),*map(str,args)],env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=35)
    print(app, 'rc='+str(result.returncode), result.stdout[-1500:],flush=True)
    return result
def expect(ok,label):
    if not ok: raise AssertionError(label)
    print('PASS '+label,flush=True)
with tempfile.TemporaryDirectory(prefix='lumen-qa-') as td:
    root=pathlib.Path(td); bin=root/'bin'; bin.mkdir(); marker=root/'events'
    sample=root/'harmless fixture.exe'; sample.write_text('plain text test fixture; not executable\n')
    other=root/'fixture.txt'; other.write_text('plain text\n')
    large=root/'oversize.exe'
    with large.open('wb') as f: f.truncate(536870913)
    base=dict(os.environ,PATH=str(bin)+':'+os.environ['PATH'],QA_MARKER=str(marker))
    def stub(name,body):
        f=bin/name; f.write_text('#!/bin/sh\n'+body+'\n'); f.chmod(0o755)
    def events():
        return marker.read_text().splitlines() if marker.exists() else []
    def clear():
        marker.unlink(missing_ok=True)
    def env(**kw):
        return dict(base,**kw)
    stub('kdialog',"""printf 'dialog:%s\\n' "$1" >> "$QA_MARKER"
case "$1" in
--menu) printf '%s\\n' "$QA_CHOICE";;
--warningyesno) exit 1;;
esac
exit 0""")
    stub('systemsettings','echo settings >> "$QA_MARKER"')
    stub('lumen-diagnostics','echo diagnostics >> "$QA_MARKER"')
    stub('flatpak',"""printf 'flatpak:%s\\n' "$1" >> "$QA_MARKER"
case "$1" in info) exit "${QA_FLATPAK_RC:-0}";; esac
exit 0""")
    stub('lumen-apps','echo apps >> "$QA_MARKER"')
    stub('sudo','echo forbidden-sudo >> "$QA_MARKER"; exit 99')
    stub('anaconda','echo forbidden-anaconda >> "$QA_MARKER"; exit 99')
    stub('clamscan','echo scanner >> "$QA_MARKER"; exit "$QA_SCAN_RC"')
    for app in ('lumen-center','lumen-compat','lumen-scan','lumen-install'):
        expect((APP/app).is_file() and os.access(APP/app,os.X_OK),app+' executable')
        subprocess.run(['bash','-n',str(APP/app)],check=True,timeout=10)
    for rc in (0,1,2):
        clear(); res=run('lumen-scan',sample,env=env(QA_SCAN_RC=str(rc)))
        expect(res.returncode==rc and events()==['scanner'],'scan propagates '+str(rc))
    for f in (root/'missing.exe',large):
        clear(); res=run('lumen-scan',f,env=env(QA_SCAN_RC='0'))
        expect(res.returncode==2 and not events(),'scan rejects '+f.name)
    # Invoke installed compat with the real Lumen scanner and a controlled ClamAV exit.
    for rc in (1,2):
        clear(); res=run('lumen-compat',sample,env=env(QA_SCAN_RC=str(rc)))
        expect(res.returncode==1 and events()==['scanner','dialog:--error'],'compat blocks scan '+str(rc))
    clear(); res=run('lumen-compat',other,env=env(QA_SCAN_RC='0'))
    expect(res.returncode==2 and events()==['dialog:--error'],'compat rejects non EXE/MSI')
    for frc,expected in [('0',['scanner','dialog:--msgbox','flatpak:info','flatpak:run']),('1',['scanner','dialog:--msgbox','flatpak:info','apps'])]:
        clear(); res=run('lumen-compat',sample,env=env(QA_SCAN_RC='0',QA_FLATPAK_RC=frc))
        expect(res.returncode==0 and events()==expected,'compat controlled dispatch '+frc)
    clear(); res=run('lumen-center',env=env(QA_CHOICE='settings'))
    expect(res.returncode==0 and events()==['dialog:--menu','settings'],'center settings dispatch')
    clear(); res=run('lumen-center',env=env(QA_CHOICE=''))
    expect(res.returncode==0 and events()==['dialog:--menu'],'center cancel')
    clear(); res=run('lumen-install',env=env())
    expect(res.returncode==0 and events()==['dialog:--warningyesno'],'installer Live cancellation without sudo or Anaconda')
    # Real scanner smoke test: no signature downloads, no malicious payload, no mocks.
    actual=run('lumen-scan',sample)
    if os.environ.get("LUMEN_QA_OPTIONAL_AV") == "1":
        expect(actual.returncode==2 and "não instalado" in actual.stdout,"optional scanner absent and fail closed")
    elif actual.returncode==0:
        print('CLAMAV_REAL=clean-fixture',flush=True)
    elif actual.returncode==2 and any(x in actual.stdout.lower() for x in ('no supported database','no database','database directory','database files','database load')):
        print('CLAMAV_REAL=missing-signatures-fail-closed',flush=True)
    else:
        raise AssertionError('unexpected real scanner result: '+str(actual.returncode))
print('APPS_SAFE_TESTS=pass',flush=True)
