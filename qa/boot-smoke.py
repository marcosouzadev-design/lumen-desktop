#!/usr/bin/env python3
import base64, json, pathlib, socket, subprocess, sys, time, shutil
mode, iso, out = sys.argv[1:]
out = pathlib.Path(out).resolve()
out.mkdir(parents=True, exist_ok=True)
iso = str(pathlib.Path(iso).resolve())
serial = out/'serial.log'
sockpath = '/tmp/lumen-qa-'+mode+'.sock'
pathlib.Path(sockpath).unlink(missing_ok=True)
args = ['qemu-system-x86_64','-machine','q35,smm=on','-accel','kvm','-cpu','host','-smp','4','-m','6144','-cdrom',iso,'-boot','order=d','-nic','none','-display','none','-device','virtio-vga','-serial',f'file:{serial}','-qmp',f'unix:{sockpath},server=on,wait=off','-no-reboot']
if mode != 'bios':
    root = pathlib.Path('/usr/share/OVMF')
    code = root/('OVMF_CODE_4M.secboot.fd' if mode=='secure' else 'OVMF_CODE_4M.fd')
    vars = root/('OVMF_VARS_4M.ms.fd' if mode=='secure' else 'OVMF_VARS_4M.fd')
    shutil.copyfile(vars,out/'vars.fd')
    args += ['-drive',f'if=pflash,format=raw,readonly=on,file={code}','-drive',f'if=pflash,format=raw,file={out/"vars.fd"}']
    if mode=='secure': args += ['-global','driver=cfi.pflash01,property=secure,value=on']
(out/'qemu-command.txt').write_text(' '.join(args)+'\n')
log = (out/'qemu.log').open('w')
p = subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT)
s = socket.socket(socket.AF_UNIX)
def rpc(cmd, **kwargs):
    f.write((json.dumps({'execute':cmd,'arguments':kwargs})+'\n').encode())
    f.flush()
    while True:
        line=f.readline()
        if not line: raise RuntimeError('QMP disconnected')
        res=json.loads(line)
        if 'error' in res: raise RuntimeError(str(res['error']))
        if 'return' in res: return res['return']
def key(k):
    rpc('human-monitor-command', **{'command-line': 'sendkey '+k+' 35'})
    time.sleep(.055)
def type_text(t):
    special={' ':'spc','/':'slash','-':'minus','=':'equal','+':'shift-equal','|':'shift-backslash',';':'semicolon','.':'dot','_':'shift-minus'}
    for c in t:
        if c in special: k=special[c]
        elif c.isascii() and c.isalnum(): k='shift-'+c.lower() if c.isupper() else c
        else: raise ValueError(c)
        key(k)
def shot(name):
    rpc('screendump',filename=str(out/(name+'.ppm')))
    subprocess.run(['convert',str(out/(name+'.ppm')),str(out/(name+'.png'))],check=True)
    (out/(name+'.ppm')).unlink()
script='''#!/bin/bash
exec > /tmp/lumen-qa-result 2>&1
printf 'LUMEN_QA_BEGIN\\n'
cat /etc/os-release
printf 'MODE='; if test -d /sys/firmware/efi; then echo UEFI; else echo BIOS; fi
printf 'SECURE='; mokutil --sb-state
printf 'SELINUX='; getenforce
printf 'FIREWALL='; systemctl is-active firewalld
printf 'PLASMA='; if pgrep -x plasmashell >/dev/null; then echo yes; else echo no; fi
printf 'WAYLAND='; if pgrep -x kwin_wayland >/dev/null; then echo yes; else echo no; fi
printf 'LIVE='; if grep -qw rd.live.image /proc/cmdline; then echo yes; else echo no; fi
printf 'ROOT='; findmnt -n -o SOURCE,FSTYPE,OPTIONS /
free -m
systemd-analyze time
for t in lumen-center lumen-compat lumen-scan lumen-install; do command -v "$t"; done
clamscan --version
printf 'LUMEN_QA_END\\n'
sudo -n tee /dev/ttyS0 </tmp/lumen-qa-result >/dev/null
'''
try:
    for _ in range(100):
        if p.poll() is not None: raise RuntimeError('QEMU exited early')
        try:
            s.connect(sockpath)
            break
        except (FileNotFoundError,ConnectionRefusedError): time.sleep(.2)
    else: raise RuntimeError('QMP unavailable')
    s.settimeout(30)
    f=s.makefile('rwb')
    f.readline()
    rpc('qmp_capabilities')
    for delay,name in [(5,'01-firmware'),(25,'02-boot'),(90,'03-live')]:
        time.sleep(delay)
        shot(name)
    # Reveal boot messages hidden by Plymouth; do not change kernel parameters.
    key('esc')
    time.sleep(5)
    shot('03b-boot-console')
    for attempt in range(2):
        if attempt==0: key('ctrl-alt-t')
        else:
            key('alt-f2')
            time.sleep(2)
            type_text('konsole')
            key('ret')
        time.sleep(5)
        shot(f'04-terminal-{attempt}')
        payload=base64.b64encode(script.encode()).decode()
        type_text('echo '+payload+' | base64 -d | tee /tmp/lumen-qa.sh')
        key('ret')
        time.sleep(1)
        type_text('bash /tmp/lumen-qa.sh')
        key('ret')
        data=''
        for _ in range(30):
            time.sleep(2)
            data=serial.read_text(errors='replace') if serial.exists() else ''
            if 'LUMEN_QA_END' in data: break
        if 'LUMEN_QA_END' in data: break
    shot('05-result')
    key('esc')
    time.sleep(2)
    shot('06-boot-console')
    data=serial.read_text(errors='replace') if serial.exists() else ''
    if 'LUMEN_QA_BEGIN' not in data or 'LUMEN_QA_END' not in data: raise RuntimeError('No verified guest report; inspect screenshots. Boot inconclusive.')
    report=data.split('LUMEN_QA_BEGIN')[-1].split('LUMEN_QA_END')[0].replace('\r','')
    (out/'guest-report.txt').write_text(report)
    required=['PLASMA=yes','WAYLAND=yes','LIVE=yes','SELINUX=Enforcing','FIREWALL=active','MODE='+('BIOS' if mode=='bios' else 'UEFI')]
    if mode=='secure': required.append('SECURE=SecureBoot enabled')
    missing=[x for x in required if x not in report.splitlines()]
    if missing: raise RuntimeError('Failed runtime assertions: '+', '.join(missing))
    (out/'status.txt').write_text('PASS: '+mode+' live desktop and runtime assertions\n')
except Exception as e:
    (out/'status.txt').write_text('NOT APPROVED: '+str(e)+'\n')
    print(e,file=sys.stderr)
    sys.exit(1)
finally:
    p.terminate()
    try: p.wait(timeout=10)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait()
    log.close()
    pathlib.Path(sockpath).unlink(missing_ok=True)
