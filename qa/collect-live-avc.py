#!/usr/bin/env python3
"""Isolated direct kernel boot. Never writes or publishes a changed ISO."""
import base64, pathlib, subprocess, sys, time, selectors, os, re

def has_marker(data, marker):
    # Serial shell may wrap output in bracketed-paste CSI and CR sequences.
    clean = re.sub(rb'\x1b\[[0-?]*[ -/]*[@-~]', b'', data).replace(b'\r', b'\n')
    return any(line.strip() == marker for line in clean.splitlines())

if sys.argv[1:] == ['--self-test']:
    assert has_marker(b'\x1b[?2004l\rLUMEN_READY\r\n\x1b[?2004hsh-5.3# ', b'LUMEN_READY')
    assert not has_marker(b'sh-5.3# echo LUMEN_READY\r\n', b'LUMEN_READY')
    assert has_marker(b'\x1b[?2004l\rLUMEN_AVC_END\r\n', b'LUMEN_AVC_END')
    print('PASS: serial marker regression tests')
    sys.exit(0)

iso,kernel,initrd,base,out=sys.argv[1:]
out=pathlib.Path(out)
common=['qemu-system-x86_64','-machine','q35','-accel','kvm','-cpu','host','-smp','4','-m','6144','-kernel',kernel,'-initrd',initrd,'-cdrom',iso,'-nic','none','-display','none','-no-reboot']
params=base+' audit=1 audit_backlog_limit=32768 log_buf_len=16M loglevel=7 rd.plymouth=0 console=tty0 console=ttyS0,115200 systemd.log_target=console systemd.log_level=info'
guest=r'''set +e
echo LUMEN_AVC_BEGIN
cat /proc/cmdline
getenforce
cat /proc/1/attr/current
for path in / /etc /usr; do findmnt -T "$path" -o TARGET,SOURCE,FSTYPE,OPTIONS; done
findmnt -t overlay,ext4,squashfs,selinuxfs
ps -eZ | head -80
rpm -q kernel-core systemd libselinux libsemanage selinux-policy selinux-policy-targeted dracut
ls -ldZ / /etc /usr /usr/etc /etc/selinux /etc/selinux/targeted /etc/selinux/targeted/contexts /etc/selinux/targeted/contexts/files /etc/selinux/targeted/policy /usr/lib/systemd/systemd
ls -laZ /etc/selinux/targeted/contexts/files /etc/selinux/targeted/policy
namei -l /etc/selinux/targeted/contexts/files/file_contexts
matchpathcon -V /etc/selinux/config /etc/selinux/targeted/contexts/files/file_contexts /etc/selinux/targeted/contexts/files/file_contexts.bin /usr/lib/systemd/systemd
restorecon -nRv /etc/selinux 2>&1
auditctl -s
ls -l /var/log/audit/ /sys/fs/selinux/ 2>&1
ausearch -m AVC,USER_AVC,SELINUX_ERR -ts boot -i
journalctl -b -k --no-pager | grep -Ei 'avc:|denied|audit_lost|SELinux'
systemctl --failed --no-pager
systemctl is-active graphical.target sddm firewalld
loginctl list-sessions --no-pager
echo LUMEN_AVC_END
'''
for mode,value in [('enforcing',1),('permissive',0)]:
    line=params+f' enforcing={value}'
    if mode=='permissive':
        # Root debug shell is transient, serial-only, in an isolated VM.
        line+=' systemd.debug_shell=ttyS1'
    (out/f'{mode}-cmdline.txt').write_text(line+'\n')
    args=common+['-append',line,'-serial',f'file:{out/(mode+"-serial.log")}']
    with (out/f'{mode}-qemu.log').open('wb') as err:
        if mode=='enforcing':
            p=subprocess.Popen(args,stdout=err,stderr=err)
            try: p.wait(timeout=120)
            except subprocess.TimeoutExpired: p.terminate()
            try: p.wait(timeout=10)
            except subprocess.TimeoutExpired: p.kill(); p.wait()
            continue
        p=subprocess.Popen(args+['-serial','stdio'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=err)
        sel=selectors.DefaultSelector(); sel.register(p.stdout,selectors.EVENT_READ)
        data=b''; sent=False; start=time.monotonic(); next_ping=30
        payload=base64.b64encode(guest.encode()).decode()
        # End marker must come from executed script, not echoed base64 command.
        cmd=('printf %s '+payload+' | base64 -d | bash\n').encode()
        try:
            with (out/'guest-audit.txt').open('wb') as f:
                while time.monotonic()-start<240 and p.poll() is None:
                    elapsed=time.monotonic()-start
                    if elapsed>=next_ping and not sent:
                        p.stdin.write(b'\necho LUMEN_READY\n'); p.stdin.flush()
                        next_ping+=10
                    for key,_ in sel.select(timeout=1):
                        chunk=os.read(key.fileobj.fileno(),65536)
                        if not chunk: continue
                        f.write(chunk); f.flush(); data+=chunk
                    if not sent and has_marker(data, b'LUMEN_READY'):
                        p.stdin.write(cmd); p.stdin.flush(); sent=True
                        print('Guest ready: audit commands sent', flush=True)
                    if has_marker(data, b'LUMEN_AVC_END'):
                        print('Guest audit end marker received', flush=True)
                        break
        finally:
            sel.close()
            p.terminate()
            try: p.wait(timeout=10)
            except subprocess.TimeoutExpired: p.kill(); p.wait()
        if not has_marker(data, b'LUMEN_AVC_END'):
            raise SystemExit('No complete guest audit report; inspect serial evidence.')
for mode in ('enforcing','permissive'):
    log=out/f'{mode}-serial.log'
    if not log.exists() or not log.stat().st_size: raise SystemExit('Missing serial log: '+mode)
(out/'status.txt').write_text('Diagnostic evidence collected only; not release approval.\n')
