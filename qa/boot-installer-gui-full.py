#!/usr/bin/env python3
import json, os, pathlib, socket, subprocess, sys, time, shutil
from gui_click_protocol import input_target
full = True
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
source=pathlib.Path(__file__).with_name('check-installer-gui-live.sh').read_text()
if full:
    # Enable accessibility only in this disposable Live session, before launch.
    anchor='if anaconda_running; then echo GUI_UNEXPECTED_ANACONDA; exit 1; fi\n/usr/bin/lumen-install &'
    assert source.count(anchor)==1
    source=source.replace(anchor,anchor.replace('/usr/bin/lumen-install &','gdbus call --session --dest org.a11y.Bus --object-path /org/a11y/bus --method org.freedesktop.DBus.Properties.Set org.a11y.Status IsEnabled "<true>"\n/usr/bin/lumen-install &'),1)
    anchor='        echo GUI_QA_END\n        sync\n        exit 0'
    assert source.count(anchor)==1
    source=source.replace(anchor,'        echo GUI_QA_END\n        sync\n        python3 "$dir/FULL.PY" >"$dir/FULL.TXT" 2>&1\n        sync\n        exit 0',1)
    (media/'FULL.PY').write_bytes(pathlib.Path(__file__).with_name('drive-installer-webui.py').read_bytes())
(media/'qa.sh').write_text(source)
disk = out/'qa-media.img'
with disk.open('wb') as fd:
    fd.truncate(32*1024*1024)
subprocess.run(['mkfs.vfat','-n','LUMENQA',str(disk)],check=True)
subprocess.run(['mcopy','-i',str(disk),str(media/'qa.sh'),'::QA.SH'],check=True)
if full: subprocess.run(['mcopy','-i',str(disk),str(media/'FULL.PY'),'::FULL.PY'],check=True)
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
    special={' ':'spc','/':('kp_divide' if os.environ.get('LUMEN_QA_FUSION2')=='1' else 'slash'),'-':'minus','=':'equal','+':'shift-equal','|':'shift-backslash',';':'semicolon','.':'dot','_':'shift-minus'}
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
    # Boot the derived engineering ISO: original signed kernel, unchanged GRUB; no debug shell.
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
    # RC7 launcher QA passed at (762,425); RC4 historical click remains (762,426).
    warning_y=425 if os.environ.get('LUMEN_QA_FUSION2')=='1' else 426
    # The left-arrow key changed selection; use an explicit absolute click.
    dims=subprocess.check_output(['identify','-format','%wx%h',str(out/'05-second-confirmation.png')],text=True).strip()
    assert dims=='1280x800', 'Unexpected resolution; review screenshot instead of guessing'
    rpc('input-send-event',events=[
        {'type':'abs','data':{'axis':'x','value':round(762*32767/1279)}},
        {'type':'abs','data':{'axis':'y','value':round(warning_y*32767/799)}}])
    time.sleep(.4)
    rpc('input-send-event',events=[{'type':'btn','data':{'down':True,'button':'left'}}])
    time.sleep(.12)
    rpc('input-send-event',events=[{'type':'btn','data':{'down':False,'button':'left'}}])
    shot('05b-confirmation-click')
    print(f'QA_FULL_LAUNCH_WARNING_CLICK=762,{warning_y}',flush=True)
    # Begin polling immediately: the guest may request Next as soon as WebUI
    # becomes ready. Do not wait 180 seconds before handling the first input.
    shot('06-authorized-launch')
    if full:
        deadline=time.monotonic()+2100
        n=0
        sequence=1
        next_count=0
        install_clicked=False
        next_shot=time.monotonic()
        full_report=out/'full-report.txt'
        while time.monotonic()<deadline:
            if p.poll() is not None: raise RuntimeError('QEMU exited during interactive installation')
            if time.monotonic()>=next_shot:
                n+=1
                shot(f'09-interactive-{n:03d}')
                next_shot=time.monotonic()+20
            copied=subprocess.run(['mcopy','-o','-i',str(disk),'::FULL.TXT',str(full_report)],
                                  capture_output=True).returncode==0
            report=full_report.read_text(errors='replace').replace('\r','') if copied else ''
            if 'GUI_FULL_INTERACTIVE_INSTALL=pass' in report.splitlines():
                assert install_clicked and next_count==3,"No verified GUI installation click"
                print(report,flush=True)
                shot('09-install-completed')
                break
            if 'Traceback (most recent call last):' in report or 'AssertionError:' in report:
                print(report,flush=True)
                raise RuntimeError('Interactive GUI automation stopped; inspect evidence')
            request_file=out/f'click-{sequence:06d}.json'
            if subprocess.run(['mcopy','-o','-i',str(disk),f'::Q{sequence:06d}.TXT',str(request_file)],
                              capture_output=True).returncode==0:
                # Guest sync precedes request publication. Refresh evidence
                # after seeing the request to avoid an earlier report snapshot.
                subprocess.run(['mcopy','-o','-i',str(disk),'::FULL.TXT',str(full_report)],check=True)
                report=full_report.read_text(errors='replace').replace('\r','')
                request=json.loads(request_file.read_text())
                assert not install_clicked,"Unexpected input after install confirmation"
                prefix=f'click-{sequence:06d}'
                shot(prefix+'-before')
                dimensions=tuple(map(int,subprocess.check_output(['identify','-format','%wx%h',str(out/(prefix+'-before.png'))],text=True).split('x')))
                method,point=input_target(request,sequence,int(time.time()),dimensions,report,next_count)
                if method=="space":
                    # The verified unique control has focus. Never guess a key,
                    # press Enter on a default button, or inject unverified tabs.
                    print("QA_GUI_QMP_FOCUSED_SPACE",sequence,request["label"],flush=True)
                    key("spc")
                else:
                    x,y=point
                    print("QA_GUI_QMP_CLICK",sequence,request["label"],x,y,flush=True)
                    rpc('input-send-event',events=[
                        {'type':'abs','data':{'axis':'x','value':round(x*32767/(dimensions[0]-1))}},
                        {'type':'abs','data':{'axis':'y','value':round(y*32767/(dimensions[1]-1))}}])
                    time.sleep(.3)
                    rpc('input-send-event',events=[{'type':'btn','data':{'down':True,'button':'left'}}])
                    time.sleep(.12)
                    rpc('input-send-event',events=[{'type':'btn','data':{'down':False,'button':'left'}}])
                if request["label"]=="next":next_count+=1
                if request["label"]=="erase data and install":install_clicked=True
                sequence+=1
                time.sleep(1)
                shot(prefix+'-after')
            time.sleep(1)
        else: raise RuntimeError('Interactive GUI completion not observed')
        print("QA_GUI_QMP_INPUT=pass",flush=True)
        rpc('system_powerdown')
        p.wait(timeout=120)
    else:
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
    if not full:
        subprocess.run(['qemu-img','compare','-f','qcow2','-F','qcow2',str(target),str(blank)],check=True)
        print('QA_GUI_DISK_UNCHANGED=pass',flush=True)
        (out/'status.txt').write_text('PASS: disposable Live launcher, cancellation, authorized local WebUI backend ready; disk unchanged; full interactive installation not qualified\n')
    else:
        changed=subprocess.run(['qemu-img','compare','-f','qcow2','-F','qcow2',str(target),str(blank)])
        assert changed.returncode==1,'GUI installation did not change disposable disk'
        print('QA_GUI_DISPOSABLE_DISK_CHANGED=pass',flush=True)
        f.close(); s.close(); pathlib.Path(sockpath).unlink(missing_ok=True)
        bootargs=args.copy()
        i=bootargs.index('-cdrom'); del bootargs[i:i+2]
        i=bootargs.index('-boot'); bootargs[i+1]='order=c,strict=on'
        i=bootargs.index('-drive',bootargs.index('usb-tablet,bus=qa_usb.0'))
        assert 'id=qa_media' in bootargs[i+1]; del bootargs[i:i+2]
        i=bootargs.index('-serial'); bootargs[i+1]=f'file:{out/"installed-serial.log"}'
        (out/'installed-command.txt').write_text(' '.join(bootargs)+'\n')
        p=subprocess.Popen(bootargs,stdout=log,stderr=subprocess.STDOUT)
        s=socket.socket(socket.AF_UNIX)
        for _ in range(150):
            if p.poll() is not None: raise RuntimeError('Installed QEMU exited')
            try:
                s.connect(sockpath); break
            except (FileNotFoundError,ConnectionRefusedError):time.sleep(.2)
        else:raise RuntimeError('Installed QMP unavailable')
        s.settimeout(30); f=s.makefile('rwb'); f.readline(); rpc('qmp_capabilities')
        for delay,name in [(10,'10-installed-firmware'),(40,'11-installed-boot'),(90,'12-installed-first-screen')]:
            time.sleep(delay)
            assert p.poll() is None
            shot(name)
        print('QA_GUI_FIRST_BOOT_CAPTURE=pass',flush=True)
        (out/'status.txt').write_text('PASS: GUI reported successful install to disposable disk; disk changed; first boot screenshots collected without ISO. First boot UI and installed security require evidence review; encrypted GUI and account setup not qualified.\n')
except Exception as e:
    (out/'status.txt').write_text('NOT APPROVED: '+str(e)+'\n')
    raise
finally:
    if p.poll() is None: p.terminate()
    try: p.wait(timeout=10)
    except subprocess.TimeoutExpired:
        p.kill()
        p.wait()
    # Preserve baseline and full evidence even if an intermediate UI gate fails.
    for name,destination in [('REPORT.TXT','guest-report.txt'),('FULL.TXT','full-report.txt')]:
        if not (out/destination).is_file():
            subprocess.run(['mcopy','-o','-i',str(disk),'::'+name,str(out/destination)],capture_output=True)
    log.close()
    s.close()
    pathlib.Path(sockpath).unlink(missing_ok=True)
