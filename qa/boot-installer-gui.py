#!/usr/bin/env python3
import json, pathlib, socket, subprocess, sys, time, shutil
mode, iso, out = sys.argv[1:]
assert mode == 'secure'
if mode not in ('bios','uefi','uefi-disabled','secure'):
    raise ValueError('Unknown firmware mode: '+mode)
out = pathlib.Path(out).resolve()
out.mkdir(parents=True, exist_ok=True)
iso = str(pathlib.Path(iso).resolve())
serial = out/'serial.log'
import secrets
sockpath = '/tmp/lumen-gui-'+secrets.token_hex(6)+'.sock'
pathlib.Path(sockpath).unlink(missing_ok=True)
args = ['qemu-system-x86_64','-machine','q35,smm=on','-accel','kvm','-cpu','host','-smp','4','-m','6144','-cdrom',iso,'-boot','order=d,strict=on','-nic','none','-display','none','-device','virtio-vga','-serial',f'file:{serial}','-qmp',f'unix:{sockpath},server=on,wait=off','-no-reboot','-device','qemu-xhci,id=qa_usb','-device','usb-tablet,bus=qa_usb.0','-drive',f'if=none,id=qa_media,format=raw,file={out/"qa-media.img"},cache=writethrough']
if mode != 'bios':
    root = pathlib.Path('/usr/share/OVMF')
    code = root/('OVMF_CODE_4M.secboot.fd' if mode in ('secure','uefi-disabled') else 'OVMF_CODE_4M.fd')
    vars = root/('OVMF_VARS_4M.ms.fd' if mode=='secure' else 'OVMF_VARS_4M.fd')
    shutil.copyfile(vars,out/'vars.fd')
    args += ['-drive',f'if=pflash,format=raw,readonly=on,file={code}','-drive',f'if=pflash,format=raw,file={out/"vars.fd"}']
    if mode in ('secure','uefi-disabled'): args += ['-global','driver=cfi.pflash01,property=secure,value=on']
target=out/'target.qcow2'
blank=out/'blank.qcow2'
assert not target.exists() and not blank.exists()
for disk in (target,blank):
    subprocess.run(['qemu-img','create','-f','qcow2',str(disk),'40G'],check=True)
args += ['-drive',f'if=none,id=target,format=qcow2,file={target}', '-device','virtio-blk-pci,drive=target,serial=LUMENGUIQA']
(out/'qemu-command.txt').write_text(' '.join(args)+'\n')
media = out/'media'
media.mkdir(exist_ok=True)
(media/'qa.sh').write_bytes(pathlib.Path(__file__).with_name('check-installer-gui-live.sh').read_bytes())
(media/'patch.py').write_bytes(pathlib.Path(__file__).with_name('patch-live-installer-r4.py').read_bytes())
disk = out/'qa-media.img'
with disk.open('wb') as fd:
    fd.truncate(32*1024*1024)
subprocess.run(['mkfs.vfat','-n','LUMENQA',str(disk)],check=True)
subprocess.run(['mcopy','-i',str(disk),str(media/'qa.sh'),'::QA.SH'],check=True)
subprocess.run(['mcopy','-i',str(disk),str(media/'patch.py'),'::PATCH.PY'],check=True)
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
    for _ in range(150):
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
    # Boot the original signed ISO: no GRUB changes, debug shell or kickstart injection.
    for delay,name in [(5,'01-firmware'),(25,'02-boot'),(90,'03-live-desktop')]:
        time.sleep(delay)
        if p.poll() is not None: raise RuntimeError('QEMU exited during boot')
        shot(name)
    rpc('device_add',driver='usb-storage',id='qa_disk',drive='qa_media',bus='qa_usb.0')
    time.sleep(10)
    key('esc')
    key('ctrl-alt-t')
    time.sleep(5)
    type_text('udisksctl mount -b /dev/disk/by-label/LUMENQA')
    key('ret')
    time.sleep(5)
    type_text('bash /run/media/liveuser/LUMENQA/QA.SH')
    key('ret')
    time.sleep(18)
    shot('04-first-confirmation')
    key('esc')
    time.sleep(20)
    shot('05-second-confirmation')
    # Only the launch warning is accepted; no partitioning or install action.
    # R2 screenshot shows Yes at (762,426) in 1280x800, already focused.
    # The left-arrow key changed selection; use an explicit absolute click.
    dims=subprocess.check_output(['identify','-format','%wx%h',str(out/'05-second-confirmation.png')],text=True).strip()
    assert dims=='1280x800', 'Unexpected resolution; review screenshot instead of guessing'
    rpc('input-send-event',events=[
        {'type':'abs','data':{'axis':'x','value':round(762*32767/1279)}},
        {'type':'abs','data':{'axis':'y','value':round(426*32767/799)}}])
    time.sleep(.4)
    rpc('input-send-event',events=[{'type':'btn','data':{'down':True,'button':'left'}}])
    time.sleep(.12)
    rpc('input-send-event',events=[{'type':'btn','data':{'down':False,'button':'left'}}])
    shot('05b-confirmation-click')
    for delay,name in [(20,'06-authorized-launch'),(40,'07-webui'),(180,'08-webui-late')]:
        time.sleep(delay)
        if p.poll() is not None: raise RuntimeError('QEMU exited during GUI launch')
        shot(name)
    p.terminate()
    p.wait(timeout=20)
    extracted=out/'guest-report.txt'
    subprocess.run(['mcopy','-i',str(disk),'::REPORT.TXT',str(extracted)],check=True)
    report=extracted.read_text(errors='replace').replace('\r','')
    print(report,flush=True)
    required=['GUI_QA_BASELINE=pass','GUI_LIVE_LAUNCHER_TRIAL=applied','GUI_WARNING_FIRST=observed','GUI_CANCEL=pass',
        'GUI_WARNING_SECOND=observed','GUI_AUTHORIZED_LAUNCH=pass','GUI_WEBUI_PROCESS=pass','GUI_WEBUI_BACKEND_READY=pass','GUI_ENFORCING_DURING=pass','GUI_QA_END']
    missing=[x for x in required if x not in report.splitlines()]
    if missing: raise RuntimeError('GUI evidence missing: '+str(missing))
    subprocess.run(['qemu-img','compare','-f','qcow2','-F','qcow2',str(target),str(blank)],check=True)
    print('QA_GUI_DISK_UNCHANGED=pass',flush=True)
    (out/'status.txt').write_text('PASS: disposable Live launcher correction, cancellation, authorized local WebUI backend ready; disk unchanged; original ISO launcher and full interactive installation not qualified\n')
except Exception as e:
    (out/'status.txt').write_text('NOT APPROVED: '+str(e)+'\n')
    raise
finally:
    if p.poll() is None: p.terminate()
    try: p.wait(timeout=10)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait()
    log.close()
    s.close()
    pathlib.Path(sockpath).unlink(missing_ok=True)
