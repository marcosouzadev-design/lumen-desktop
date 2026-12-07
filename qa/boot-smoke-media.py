#!/usr/bin/env python3
import json, pathlib, socket, subprocess, sys, time, shutil
mode, iso, out = sys.argv[1:]
out = pathlib.Path(out).resolve()
out.mkdir(parents=True, exist_ok=True)
iso = str(pathlib.Path(iso).resolve())
serial = out/'serial.log'
sockpath = '/tmp/lumen-qa-'+mode+'.sock'
pathlib.Path(sockpath).unlink(missing_ok=True)
args = ['qemu-system-x86_64','-machine','q35,smm=on','-accel','kvm','-cpu','host','-smp','4','-m','6144','-cdrom',iso,'-boot','order=d,strict=on','-nic','none','-display','none','-device','virtio-vga','-serial',f'file:{serial}','-qmp',f'unix:{sockpath},server=on,wait=off','-no-reboot','-device','qemu-xhci,id=qa_usb','-drive',f'if=none,id=qa_media,format=raw,readonly=on,file={out/"qa-media.iso"}']
if mode != 'bios':
    root = pathlib.Path('/usr/share/OVMF')
    code = root/('OVMF_CODE_4M.secboot.fd' if mode=='secure' else 'OVMF_CODE_4M.fd')
    vars = root/('OVMF_VARS_4M.ms.fd' if mode=='secure' else 'OVMF_VARS_4M.fd')
    shutil.copyfile(vars,out/'vars.fd')
    args += ['-drive',f'if=pflash,format=raw,readonly=on,file={code}','-drive',f'if=pflash,format=raw,file={out/"vars.fd"}']
    if mode=='secure': args += ['-global','driver=cfi.pflash01,property=secure,value=on']
(out/'qemu-command.txt').write_text(' '.join(args)+'\n')
media = out/'media'
media.mkdir(exist_ok=True)
(media/'qa.sh').write_text("#!/bin/bash\nexec >/dev/ttyS0 2>&1\nprintf 'LUMEN_QA_BEGIN\\n'\ncat /etc/os-release\nprintf 'MODE='; if test -d /sys/firmware/efi; then echo UEFI; else echo BIOS; fi\nprintf 'SECURE='; mokutil --sb-state\nprintf 'SELINUX='; getenforce\nprintf 'FIREWALL='; systemctl is-active firewalld\nprintf 'PLASMA='; if pgrep -x plasmashell >/dev/null; then echo yes; else echo no; fi\nprintf 'WAYLAND='; if pgrep -x kwin_wayland >/dev/null; then echo yes; else echo no; fi\nprintf 'LIVE='; if grep -qw rd.live.image /proc/cmdline; then echo yes; else echo no; fi\nprintf 'GRAPHICAL='; systemctl is-active graphical.target\nprintf 'ROOT='; findmnt -n -o SOURCE,FSTYPE,OPTIONS /\ncat /proc/cmdline\nloginctl list-sessions --no-pager\nsystemctl --failed --no-pager\nsystemctl status bootloader-update.service --no-pager || true\njournalctl -b -u bootloader-update.service --no-pager -n 60 || true\nfree -m\nsystemd-analyze time\nfor t in lumen-center lumen-compat lumen-scan lumen-install; do command -v \"$t\" || true; done\nclamscan --version\nprintf 'LUMEN_QA_END\\n'\n")
subprocess.run(['xorriso','-as','mkisofs','-V','LUMENQA','-J','-R','-o',str(out/'qa-media.iso'),str(media)],check=True)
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
    # Leave default bootloader selection and kernel arguments untouched.
    for delay,name in [(5,'01-firmware'),(25,'02-boot'),(90,'03-live-120s'),(120,'04-live-240s'),(120,'05-live-360s')]:
        time.sleep(delay)
        if p.poll() is not None: raise RuntimeError('QEMU exited during boot')
        shot(name)
    # Add read-only QA media only after the default boot attempt.
    rpc('device_add',driver='usb-storage',id='qa_disk',drive='qa_media',bus='qa_usb.0')
    time.sleep(10)
    shot('06-media')
    for attempt in range(3):
        if attempt == 0:
            key('alt-f2')
            time.sleep(2)
            type_text('konsole')
            key('ret')
        elif attempt == 1:
            key('ctrl-alt-t')
        else:
            key('alt-f2')
            time.sleep(2)
            type_text('konsole')
            key('ret')
        time.sleep(6)
        shot(f'07-terminal-{attempt}')
        # Avoid a long base64 payload typed via emulated keyboard.
        type_text('sudo -n mount -o ro /dev/disk/by-label/LUMENQA /mnt')
        key('ret')
        time.sleep(4)
        shot(f'08-mount-{attempt}')
        type_text('sudo -n bash /mnt/qa.sh')
        key('ret')
        for _ in range(30):
            time.sleep(2)
            data=serial.read_text(errors='replace') if serial.exists() else ''
            if 'LUMEN_QA_END' in data: break
        shot(f'09-result-{attempt}')
        if 'LUMEN_QA_END' in data: break
    data=serial.read_text(errors='replace') if serial.exists() else ''
    if 'LUMEN_QA_BEGIN' not in data or 'LUMEN_QA_END' not in data:
        raise RuntimeError('No verified guest report; inspect timed screenshots and terminal/mount evidence. Firmware boot remains inconclusive.')
    report=data.split('LUMEN_QA_BEGIN')[-1].split('LUMEN_QA_END')[0].replace('\r','')
    (out/'guest-report.txt').write_text(report)
    print(report)
    required=['PLASMA=yes','WAYLAND=yes','LIVE=yes','SELINUX=Enforcing','FIREWALL=active','GRAPHICAL=active','MODE='+('BIOS' if mode=='bios' else 'UEFI')]
    if mode=='secure': required.append('SECURE=SecureBoot enabled')
    elif mode=='uefi': required.append('SECURE=SecureBoot disabled')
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
    s.close()
    pathlib.Path(sockpath).unlink(missing_ok=True)
