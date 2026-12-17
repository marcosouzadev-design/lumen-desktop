#!/usr/bin/env python3
import json, pathlib, socket, subprocess, sys, time, shutil
mode, iso, out = sys.argv[1:4]
if mode not in ('bios','uefi','uefi-disabled','secure'):
    raise ValueError('Unknown firmware mode: '+mode)
out = pathlib.Path(out).resolve()
out.mkdir(parents=True, exist_ok=True)
iso = str(pathlib.Path(iso).resolve())
serial = out/'serial.log'
sockpath = '/tmp/lumen-qa-'+mode+'.sock'
pathlib.Path(sockpath).unlink(missing_ok=True)
args = ['qemu-system-x86_64','-machine','q35,smm=on','-accel','kvm','-cpu','host','-smp','4','-m','6144','-cdrom',iso,'-boot','order=d,strict=on','-nic','none','-display','none','-device','virtio-vga','-serial',f'file:{serial}','-qmp',f'unix:{sockpath},server=on,wait=off','-no-reboot','-device','qemu-xhci,id=qa_usb','-drive',f'if=none,id=qa_media,format=raw,file={out/"qa-media.img"},cache=writethrough']
if mode != 'bios':
    root = pathlib.Path('/usr/share/OVMF')
    code = root/('OVMF_CODE_4M.secboot.fd' if mode in ('secure','uefi-disabled') else 'OVMF_CODE_4M.fd')
    vars = root/('OVMF_VARS_4M.ms.fd' if mode=='secure' else 'OVMF_VARS_4M.fd')
    shutil.copyfile(vars,out/'vars.fd')
    args += ['-drive',f'if=pflash,format=raw,readonly=on,file={code}','-drive',f'if=pflash,format=raw,file={out/"vars.fd"}']
    if mode in ('secure','uefi-disabled'): args += ['-global','driver=cfi.pflash01,property=secure,value=on']
(out/'qemu-command.txt').write_text(' '.join(args)+'\n')
media = out/'media'
media.mkdir(exist_ok=True)
optional_av = '--optional-av' in sys.argv[4:]
fusion2 = '--fusion2' in sys.argv[4:]
consolidated = '--fusion2-consolidated' in sys.argv[4:]
assert not consolidated or fusion2
if fusion2 and ('--native-live' not in sys.argv[4:] or '--signature' in sys.argv[4:]):
    raise ValueError('Fusion2 requires native first-appearance gate, not old signature trial')
(media/'qa.sh').write_text("#!/bin/bash\nset -u\ndir=$(cd -- \"$(dirname -- \"$0\")\" && pwd)\ntmp=\"$dir/REPORT.TMP\"\nreport=\"$dir/REPORT.TXT\"\n(\nprintf 'LUMEN_QA_BEGIN\\n'\nprintf 'USER='; id -un\ncat /etc/os-release\nprintf 'MODE='; if test -d /sys/firmware/efi; then echo UEFI; else echo BIOS; fi\nprintf 'SECURE='; mokutil --sb-state\nprintf 'SELINUX='; getenforce\nprintf 'FIREWALL='; systemctl is-active firewalld\nprintf 'PLASMA='; if pgrep -u \"$(id -u)\" -x plasmashell >/dev/null; then echo yes; else echo no; fi\nprintf 'WAYLAND='; if pgrep -u \"$(id -u)\" -x kwin_wayland >/dev/null; then echo yes; else echo no; fi\nprintf 'SESSION_TYPE=%s\\n' \"${XDG_SESSION_TYPE:-unknown}\"\nprintf 'LIVE='; if grep -qw rd.live.image /proc/cmdline; then echo yes; else echo no; fi\nprintf 'GRAPHICAL='; systemctl is-active graphical.target\nprintf 'ROOT='; findmnt -n -o SOURCE,FSTYPE,OPTIONS /\ncat /proc/cmdline\nloginctl list-sessions --no-pager\nsystemctl --failed --no-pager\nprintf 'BOOTUPD_ACTIVE='; systemctl show -p ActiveState --value bootloader-update.service\nprintf 'BOOTUPD_CONDITION='; systemctl show -p ConditionResult --value bootloader-update.service\nprintf 'BOOTUPD_RESULT='; systemctl show -p Result --value bootloader-update.service\nprintf 'FAILED_COUNT='; systemctl --failed --no-legend --plain | wc -l\nsystemctl status bootloader-update.service --no-pager || true\njournalctl -b -u bootloader-update.service --no-pager -n 60 || true\nprintf '\\n=== MCE SERVICE DIAGNOSTICS ===\\n'\nsystemctl status mcelog.service --no-pager || true\nsystemctl cat mcelog.service --no-pager || true\nsystemctl show mcelog.service -p ActiveState -p SubState -p Result -p ExecMainCode -p ExecMainStatus -p ConditionResult -p ExecStart -p ExecCondition -p FragmentPath\njournalctl -b -u mcelog.service --no-pager -n 100 || true\nprintf '\\n=== GUEST CPU AND MCE DEVICE ===\\n'\nlscpu\nhead -n 28 /proc/cpuinfo\nls -l /dev/mcelog /sys/devices/system/machinecheck /sys/devices/system/edac/mc 2>&1 || true\nrpm -q mcelog rasdaemon || true\ncommand -v mcelog || true\nif command -v mcelog >/dev/null; then\n    mcelog --is-cpu-supported\n    printf 'MCE_CPU_SUPPORTED_RC=%s\\n' \"$?\"\nfi\nprintf 'MCE_ACTIVE='; systemctl show -p ActiveState --value mcelog.service\nprintf 'MCE_RESULT='; systemctl show -p Result --value mcelog.service\nprintf 'MCE_CONDITION='; systemctl show -p ConditionResult --value mcelog.service\nprintf 'MCE_GUARD='\nif systemctl show -p ExecCondition --value mcelog.service | grep -Fq -- '--is-cpu-supported'; then echo yes; else echo no; fi\nprintf 'MCE_DEVICE='; if test -c /dev/mcelog; then echo yes; else echo no; fi\nprintf '=== EDAC module availability and loaded drivers (diagnostic) ===\\n'\nmodinfo edac_mce_amd 2>&1 || true\nlsmod | grep -E '(^edac|amd64_edac|mce)' || true\n\nprintf '=== END MCE DIAGNOSTICS ===\\n'\n\nfree -m\nsystemd-analyze time\nfor t in lumen-center lumen-compat lumen-scan lumen-install; do command -v \"$t\" || true; done\nclamscan --version\nprintf '\\n=== LUMEN APPLICATION SAFE FUNCTIONAL QA ===\\n'\npython3 \"$dir/APPS.PY\"\nprintf 'APPS_TEST_RC=%s\\n' \"$?\"\n\nprintf '\\n=== LUMEN MANAGED AV QA ===\\n'\npython3 \"$dir/MANAGED.PY\"\nprintf 'MANAGED_AV_RC=%s\\n' \"$?\"\n\nif test -f \"$dir/SIGN.PY\"; then python3 \"$dir/SIGN.PY\"; printf 'SIGNATURE_RUNTIME_RC=%s\\n' \"$?\"; fi\nprintf 'LUMEN_QA_END\\n'\n) > \"$tmp\" 2>&1\nmv -f \"$tmp\" \"$report\" && sync \"$report\" && sync\nprintf 'QA report saved: %s\\n' \"$report\"\n")
if optional_av:
    p = media/'qa.sh'
    s = p.read_text()
    assert s.count("clamscan --version\n")==1
    s=s.replace("clamscan --version\n","")
    s=s.replace('python3 "$dir/APPS.PY"','LUMEN_QA_OPTIONAL_AV=1 python3 "$dir/APPS.PY"')
    p.write_text(s)
if '--native-live' in sys.argv[4:]:
    p=media/'qa.sh'
    s=p.read_text()
    s=s.replace('set -u\n','set -u\nexport LC_ALL=C.UTF-8\n',1)
    anchor='python3 "$dir/APPS.PY"'
    assert s.count(anchor)==1
    # Must run before the prior opt-in Signature application and any app tests.
    line=next(line for line in s.splitlines() if anchor in line)
    s=s.replace(line,'python3 "$dir/NATIVE.PY"\nprintf \'QA_NATIVE_RC=%s\\n\' "$?"\n'+line,1)
    p.write_text(s)
disk = out/'qa-media.img'
with disk.open('wb') as fd:
    fd.truncate(32*1024*1024)
subprocess.run(['mkfs.vfat','-n','LUMENQA',str(disk)],check=True)
subprocess.run(['mcopy','-i',str(disk),str(media/'qa.sh'),'::QA.SH'],check=True)
subprocess.run(['mcopy','-i',str(disk),str(pathlib.Path(__file__).with_name('test-live-apps.py')),'::APPS.PY'],check=True)
subprocess.run(['mcopy','-i',str(disk),str(pathlib.Path(__file__).with_name('verify-optional-av-base.py' if optional_av else 'test-av-managed-017.py')),'::MANAGED.PY'],check=True)
native_live = '--native-live' in sys.argv[4:]
if native_live:
    subprocess.run(['mcopy','-i',str(disk),str(pathlib.Path(__file__).with_name('test-live-fusion2.py' if fusion2 else 'test-live-signature-default.py')),'::NATIVE.PY'],check=True)
signature_trial = mode == 'secure' and '--signature' in sys.argv[4:]
if signature_trial:
    subprocess.run(['mcopy','-i',str(disk),str(pathlib.Path(__file__).with_name('test-signature-runtime.py')),'::SIGN.PY'],check=True)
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
    special={' ':'spc','/':('kp_divide' if fusion2 else 'slash'),'-':'minus','=':'equal','+':'shift-equal','|':'shift-backslash',';':'semicolon','.':'dot','_':'shift-minus'}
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
    for delay,name in [(5,'01-firmware'),(25,'02-boot'),(90,'03-live-120s')]:
        time.sleep(delay)
        if p.poll() is not None: raise RuntimeError('QEMU exited during boot')
        shot(name)
    # Attach a disposable FAT data disk only after firmware boot.
    rpc('device_add',driver='usb-storage',id='qa_disk',drive='qa_media',bus='qa_usb.0')
    time.sleep(10)
    key('esc')
    shot('06-media')
    for attempt in range(2):
        key('ctrl-alt-t')
        time.sleep(5)
        shot(f'07-terminal-{attempt}')
        # Active desktop user mounts removable media via the normal UDisks policy.
        type_text('udisksctl mount -b /dev/disk/by-label/LUMENQA')
        key('ret')
        time.sleep(5)
        shot(f'08-mount-{attempt}')
        type_text('bash /run/media/liveuser/LUMENQA/QA.SH')
        key('ret')
        time.sleep(100)
        shot(f'09-result-{attempt}')
        type_text('udisksctl unmount -b /dev/disk/by-label/LUMENQA')
        key('ret')
        time.sleep(6)
        shot(f'10-unmount-{attempt}')
    # End QEMU before accessing the filesystem from the host.
    p.terminate()
    p.wait(timeout=15)
    extracted = out/'guest-report.txt'
    result = subprocess.run(['mcopy','-i',str(disk),'::REPORT.TXT',str(extracted)],capture_output=True,text=True)
    if result.returncode:
        raise RuntimeError('No guest report on auxiliary FAT media: '+result.stderr.strip())
    data=extracted.read_text(errors='replace').replace('\r','')
    if not data.startswith('LUMEN_QA_BEGIN\n') or not data.rstrip().endswith('LUMEN_QA_END'):
        raise RuntimeError('Incomplete guest report; runtime not approved')
    report=data.split('LUMEN_QA_BEGIN',1)[1].split('LUMEN_QA_END',1)[0]
    print(report)
    required=['MANAGED_AV_TESTS=pass','MANAGED_AV_RC=0','APPS_SAFE_TESTS=pass','APPS_TEST_RC=0','BOOTUPD_ACTIVE=inactive','BOOTUPD_CONDITION=no','BOOTUPD_RESULT=success','FAILED_COUNT=0','SESSION_TYPE=wayland','USER=liveuser','PLASMA=yes','WAYLAND=yes','LIVE=yes','SELINUX=Enforcing','FIREWALL=active','GRAPHICAL=active','MODE='+('BIOS' if mode=='bios' else 'UEFI')]
    if optional_av:
        required.remove('MANAGED_AV_TESTS=pass')
        required.append('LUMEN_OPTIONAL_AV_RUNTIME=pass')
    if mode=='secure': required.append('SECURE=SecureBoot enabled')
    elif mode=='uefi-disabled': required.append('SECURE=SecureBoot disabled')
    elif mode=='uefi': required.append("SECURE=This system doesn't support Secure Boot")
    elif mode=='bios': required.append('SECURE=EFI variables are not supported on this system')
    if signature_trial: required += ['SIGNATURE_RUNTIME=pass','SIGNATURE_RUNTIME_RC=0']
    if native_live: required += ['QA_NATIVE_RC=0','QA_LIVE_NATIVE_FIRST_APPEARANCE=pass','QA_LIVE_PTBR_SESSION=pass','QA_LIVE_BRANDING=pass','QA_LIVE_LDCONFIG_CONDITION_SKIP=pass']
    if fusion2: required += ['FUSION2_LIVE_TIMEZONE=pass','FUSION2_LIVE_KEYBOARD=pass','FUSION2_DARK_DEFAULT=pass','FUSION2_THEME_SWITCH=pass','FUSION2_ABOUT_METADATA=pass']
    if consolidated: required += ['FUSION2_CONSOLIDATED_RUNTIME=pass']
    lines=set(report.splitlines())
    if 'MCE_GUARD=yes' not in lines:
        raise RuntimeError('Missing effective mcelog CPU compatibility guard')
    if 'MCE_CPU_SUPPORTED_RC=0' in lines:
        if 'MCE_DEVICE=yes' in lines:
            required += ['MCE_ACTIVE=active','MCE_RESULT=success']
        elif 'MCE_DEVICE=no' in lines:
            required += ['MCE_ACTIVE=inactive','MCE_CONDITION=no','MCE_RESULT=success']
        else:
            raise RuntimeError('Missing MCE device evidence')
    elif 'MCE_CPU_SUPPORTED_RC=1' in lines:
        if 'MCE_DEVICE=yes' in lines:
            required += ['MCE_ACTIVE=inactive','MCE_RESULT=exec-condition']
        elif 'MCE_DEVICE=no' in lines:
            required += ['MCE_ACTIVE=inactive','MCE_CONDITION=no','MCE_RESULT=success']
        else:
            raise RuntimeError('Missing MCE device evidence')
    else:
        raise RuntimeError('Unexpected or missing mcelog CPU support result')
    missing=[x for x in required if x not in report.splitlines()]
    if missing: raise RuntimeError('Failed runtime assertions: '+', '.join(missing))
    (out/'status.txt').write_text('PASS: '+mode+' live desktop and runtime assertions\n')
except Exception as e:
    (out/'status.txt').write_text('NOT APPROVED: '+str(e)+'\n')
    print(e,file=sys.stderr)
    sys.exit(1)
finally:
    if p.poll() is None: p.terminate()
    try: p.wait(timeout=10)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait()
    log.close()
    s.close()
    pathlib.Path(sockpath).unlink(missing_ok=True)
