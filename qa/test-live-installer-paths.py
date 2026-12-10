#!/usr/bin/env python3
"""Regression for Fedora usr merge, distinct paths, hardlinks and path containment."""
import importlib.util, os, pathlib, subprocess, tempfile, unittest
spec=importlib.util.spec_from_file_location("patcher",pathlib.Path(__file__).with_name("patch-live-installer-r4.py"))
p=importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
class Paths(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=pathlib.Path(self.tmp.name)/"root"
        self.bin=self.root/"usr/bin"
        self.bin.mkdir(parents=True)
        self.sbin=self.root/"usr/sbin"
        self.file=self.bin/"liveinst"
        self.file.write_text("#!/bin/bash\nexit 0\n")
        self.file.chmod(0o755)
    def test_single(self):
        self.assertEqual(p.liveinst_paths(self.root),[self.file])
    def test_directory_alias(self):
        self.sbin.symlink_to("bin",target_is_directory=True)
        self.assertEqual(p.liveinst_paths(self.root),[self.file])
    def test_file_alias(self):
        self.sbin.mkdir()
        (self.sbin/"liveinst").symlink_to("../bin/liveinst")
        self.assertEqual(p.liveinst_paths(self.root),[self.file])
    def test_hardlinks(self):
        self.sbin.mkdir()
        other=self.sbin/"liveinst"
        os.link(self.file,other)
        self.assertEqual(p.liveinst_paths(self.root),[self.file,other])
    def test_equal_copies(self):
        self.sbin.mkdir()
        other=self.sbin/"liveinst"
        other.write_bytes(self.file.read_bytes())
        other.chmod(0o755)
        self.assertEqual(p.liveinst_paths(self.root),[self.file,other])
    def test_divergent(self):
        self.sbin.mkdir()
        other=self.sbin/"liveinst"
        other.write_text("#!/bin/bash\nexit 1\n")
        other.chmod(0o755)
        with self.assertRaises(AssertionError): p.liveinst_paths(self.root)
    def test_escape(self):
        outside=pathlib.Path(self.tmp.name)/"outside"
        outside.mkdir()
        (outside/"liveinst").write_text("test")
        self.sbin.symlink_to(outside,target_is_directory=True)
        with self.assertRaises(AssertionError): p.liveinst_paths(self.root)
    def test_launcher(self):
        source="#!/bin/bash\n# rd.live.image\nkdialog --warningyesno test || exit 0\n"+p.OLD+"\n"
        new=p.launcher_source(source)
        self.assertIn(p.NEW,new)
        self.assertNotIn("--webui",new)
        subprocess.run(["bash","-n"],input=new,text=True,check=True)
if __name__=="__main__":
    unittest.main()
