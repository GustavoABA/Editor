#!/usr/bin/env python3
"""Create a deterministic, standalone Python installer for Linux guests."""
import argparse
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[2]
NAME = "cut-editor-installer.pyz"
MODULES = tuple(sorted(("install.py", "deployment_bundle.py", "host.py", "updater.py",
                        "release_monitor.py", "status_export.py")))
ENTRY = "from install import main\nmain()\n"
MAX_BYTES = 1024 * 1024

def create(root, output):
    with zipfile.ZipFile(output, mode="x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in (*MODULES, "LICENSE", "__main__.py"):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            payload = (ENTRY.encode() if name == "__main__.py" else
                       (root / "LICENSE").read_bytes() if name == "LICENSE" else
                       (root / "deploy/mobile" / name).read_bytes())
            archive.writestr(info, payload)
    if output.stat().st_size > MAX_BYTES:
        output.unlink()
        raise ValueError("Instalador acima do limite.")

def verify(root, archive_path):
    if archive_path.stat().st_size > MAX_BYTES:
        raise ValueError("Instalador acima do limite.")
    expected = set(MODULES) | {"LICENSE", "__main__.py"}
    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
        if len(names) != len(expected) or set(names) != expected:
            raise ValueError("Instalador contém arquivos inesperados ou incompletos.")
        for name in names:
            payload = (ENTRY.encode() if name == "__main__.py" else
                       (root / "LICENSE").read_bytes() if name == "LICENSE" else
                       (root / "deploy/mobile" / name).read_bytes())
            if archive.read(name) != payload:
                raise ValueError("Instalador diverge do código aprovado: " + name)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    create(ROOT, args.output)
