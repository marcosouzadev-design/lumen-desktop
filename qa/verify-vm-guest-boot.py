#!/usr/bin/env python3
"""Disposable offline guest boot through the real unprivileged libvirt session.

The only guest code is an original 16-bit boot sector emitting a serial marker.
No network, external ISO, Windows code, real disks, persistent VM or elevated access.
"""
import hashlib, os, pathlib, secrets, stat, subprocess, tempfile, time
import xml.etree.ElementTree as ET

MARKER=b"LUMEN-QA-GUEST-BOOT-PASS\r\n"
def boot_sector():
    # BIOS entry: initialize COM1 (115200 8N1), then poll transmitter readiness
    # and send each byte. Halt forever, with no disk writes or other operations.
    code=bytearray.fromhex("fa31c08ed88ed0bc007cfb baf90330c0ee bafb03b080ee baf803b001ee 4230c0ee bafb03b003ee bafa03b0c7ee bafc03b00bee")
    for byte in MARKER:
        code.extend(bytes.fromhex("bafd03eca82074fb baf803b0"))
        code.extend((byte,0xee))
    code.extend(bytes.fromhex("faf4ebfd"))
    assert len(code)<510
    return bytes(code).ljust(510,b"\0")+b"\x55\xaa"

def main():
    assert os.getuid()!=0 and os.environ.get("USER")=="lumenqa"
    assert pathlib.Path("/etc/lumen-qa/session-fixture-ready").is_file()
    assert "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split()
    context=pathlib.Path("/proc/self/attr/current").read_text().strip()
    print("QA_VM_SELINUX_CONTEXT="+context,flush=True)
    assert ":initrc_t:" not in context
    home=pathlib.Path.home()
    assert home.is_dir() and home.stat().st_uid==os.getuid()
    kvm=pathlib.Path("/dev/kvm")
    accelerated=kvm.exists() and stat.S_ISCHR(kvm.stat().st_mode) and os.access(kvm,os.R_OK|os.W_OK)
    mode="kvm" if accelerated else "qemu"
    print("QA_VM_ACCELERATION="+mode,flush=True)
    name="lumen-qa-"+secrets.token_hex(8)
    prefix=["/usr/bin/virsh","--connect","qemu:///session"]
    def call(*args,check=True,timeout=40):
        p=subprocess.run(prefix+list(args),text=True,capture_output=True,timeout=timeout)
        print("QA_VM_COMMAND",args,"RC",p.returncode,p.stdout[-3000:],p.stderr[-3000:],flush=True)
        if check: assert p.returncode==0,args
        return p
    before=call("list","--all","--name").stdout.split()
    assert name not in before
    with tempfile.TemporaryDirectory(prefix=".lumen-qa-guest-",dir=home) as td:
        root=pathlib.Path(td)
        disk=root/"boot.raw"
        serial=root/"serial.log"
        xml=root/"guest.xml"
        with disk.open("xb") as f:
            f.write(boot_sector())
            f.truncate(1024*1024)
        digest=hashlib.sha256(disk.read_bytes()).hexdigest()
        domain=ET.Element("domain",type=mode)
        ET.SubElement(domain,"name").text=name
        ET.SubElement(domain,"memory",unit="MiB").text="128"
        ET.SubElement(domain,"vcpu").text="1"
        osnode=ET.SubElement(domain,"os")
        ET.SubElement(osnode,"type",arch="x86_64").text="hvm"
        ET.SubElement(osnode,"boot",dev="hd")
        devices=ET.SubElement(domain,"devices")
        storage=ET.SubElement(devices,"disk",type="file",device="disk")
        ET.SubElement(storage,"driver",name="qemu",type="raw")
        ET.SubElement(storage,"source",file=str(disk))
        ET.SubElement(storage,"target",dev="vda",bus="virtio")
        ET.SubElement(storage,"readonly")
        port=ET.SubElement(devices,"serial",type="file")
        ET.SubElement(port,"source",path=str(serial))
        ET.SubElement(port,"target",port="0")
        ET.SubElement(ET.SubElement(devices,"video"),"model",type="none")
        ET.ElementTree(domain).write(xml,encoding="utf-8")
        try:
            call("create",str(xml),timeout=60)
            actual=ET.fromstring(call("dumpxml",name).stdout)
            assert actual.attrib["type"]==mode
            assert not actual.findall("./devices/interface")
            disks=actual.findall("./devices/disk")
            assert len(disks)==1 and disks[0].find("readonly") is not None
            assert disks[0].find("source").attrib["file"]==str(disk)
            for _ in range(45):
                if serial.is_file() and MARKER in serial.read_bytes():break
                time.sleep(1)
            else: raise AssertionError("Guest did not emit boot marker")
            print("QA_VM_GUEST_SERIAL=pass",flush=True)
            assert call("domstate",name).stdout.strip()=="running"
        finally:
            if name in call("list","--name").stdout.split():
                call("destroy",name)
            assert name not in call("list","--all","--name").stdout.split()
            assert hashlib.sha256(disk.read_bytes()).hexdigest()==digest
        print("QA_VM_TRANSIENT_CLEANUP=pass",flush=True)
    print("QA_VM_GUEST_BOOT=pass",flush=True)

if __name__=="__main__":
    main()
