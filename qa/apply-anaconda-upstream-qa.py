#!/usr/bin/env python3
"""Strict, QA-only application of an upstream Anaconda patch. No fuzzy matching."""
import json
import pathlib
import subprocess
import sys
import importlib.util

EXPECTED = {
    "pyanaconda/modules/payloads/payload/rpm_ostree/installation.py",
    "pyanaconda/modules/storage/devicetree/fsset.py",
    "pyanaconda/modules/storage/installation.py",
}

def discover_root(rpm_files, package_origin):
    """Resolve only a unique complete RPM-owned system package tree."""
    roots = None
    for relative in sorted(EXPECTED):
        suffix = "/" + relative
        candidates = {
            pathlib.Path(path[:-len(suffix)])
            for path in rpm_files
            if path.endswith(suffix) and path.startswith(("/usr/lib/", "/usr/lib64/"))
        }
        roots = candidates if roots is None else roots & candidates
    if not roots or len(roots) != 1:
        raise ValueError(f"Expected one complete RPM Anaconda tree; found {roots}")
    root = roots.pop()
    if package_origin != root / "pyanaconda" / "__init__.py":
        raise ValueError(f"Python import origin {package_origin} differs from RPM tree {root}")
    return root

def installed_root():
    packages = subprocess.check_output(
        ["rpm", "-qa", "--qf", "%{NAME}\n"], text=True).splitlines()
    packages = sorted(set(name for name in packages if name == "anaconda" or name.startswith("anaconda-")))
    if not packages:
        raise ValueError("Anaconda RPMs not installed")
    print("QA_ANACONDA_RPMS=" + ",".join(packages), flush=True)
    files = subprocess.check_output(["rpm", "-ql", *packages], text=True).splitlines()
    module = importlib.util.find_spec("pyanaconda")
    if module is None or not module.origin:
        raise ValueError("Cannot locate pyanaconda import")
    root = discover_root(files, pathlib.Path(module.origin))
    for relative in sorted(EXPECTED):
        path = root / relative
        owner = subprocess.check_output(["rpm", "-qf", "--qf", "%{NAME}\n", str(path)], text=True).strip()
        if owner not in packages:
            raise ValueError(f"Unexpected RPM owner: {path}: {owner}")
        print(f"QA_ANACONDA_MODULE={path} owner={owner}", flush=True)
    return root

def prepare(root, spec):
    """Validate every hunk and compile every result before writing any file."""
    if {item["path"] for item in spec["files"]} != EXPECTED or len(spec["files"]) != 3:
        raise ValueError("Unexpected patch file list")
    changes = {}
    for item in spec["files"]:
        path = root / item["path"]
        if not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"Unexpected path: {path}")
        source = path.read_text()
        for hunk in item["hunks"]:
            before, after = hunk["old"], hunk["new"]
            if before == after or source.count(before) != 1:
                raise ValueError(f"Upstream context does not match exactly: {item['path']}")
            source = source.replace(before, after, 1)
        compile(source, str(path), "exec")
        changes[path] = source
    return changes

def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: QA patch spec JSON")
    if "rd.live.image" not in pathlib.Path("/proc/cmdline").read_text().split():
        raise SystemExit("Refusing to modify installed system")
    if "systemd.debug_shell=1" not in pathlib.Path("/proc/cmdline").read_text().split():
        raise SystemExit("Private QA boot required")
    if subprocess.check_output(["getenforce"], text=True).strip() != "Enforcing":
        raise SystemExit("SELinux must remain Enforcing")
    root = installed_root()
    spec = json.loads(pathlib.Path(sys.argv[1]).read_text())
    print("QA_UPSTREAM_PATCH_SOURCE=" + spec["upstream"], flush=True)
    changes = prepare(root, spec)
    for path, source in changes.items():
        # Write only matched Anaconda modules in the disposable Live overlay.
        path.write_text(source)
        subprocess.run(["restorecon", "-v", str(path)], check=True)
        subprocess.run([sys.executable, "-m", "py_compile", str(path)], check=True)
        print("QA_UPSTREAM_PATCHED=" + str(path), flush=True)
    print("QA_UPSTREAM_PATCH=applied", flush=True)

if __name__ == "__main__":
    main()
