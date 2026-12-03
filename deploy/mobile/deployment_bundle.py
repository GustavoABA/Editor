#!/usr/bin/env python3
"""Build and inspect the small, reproducible F13 host deployment bundle."""
import argparse
import gzip
import hashlib
import io
from pathlib import Path
import tarfile

ROOT = Path(__file__).resolve().parents[2]
NAME = "cut-editor-deploy.tar.gz"
FILES = tuple(sorted((
    "LICENSE",
    "docker-compose.yml",
    "Caddyfile",
    "deploy/mobile/compose.lite.yml",
    "deploy/mobile/host.py",
    "deploy/mobile/updater.py",
    "deploy/mobile/backup.py",
    "deploy/mobile/release_monitor.py",
    "deploy/mobile/release_gate.py",
    "deploy/mobile/status_export.py",
    "deploy/mobile/deployment_bundle.py",
    "deploy/mobile/install.py",
    "deploy/mobile/lan_probe.py",
    "deploy/mobile/installer_zipapp.py",
    "deploy/mobile/README.md",
    "deploy/mobile/cut-editor.service",
    "deploy/mobile/cut-editor.openrc",
    "deploy/mobile/cut-editor-monitor.service",
    "deploy/mobile/cut-editor-monitor.timer",
    "deploy/mobile/cut-editor-status.service",
    "deploy/mobile/cut-editor-status.timer",
)))
MAX_BUNDLE_BYTES = 4 * 1024 * 1024

def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

def create(root, output):
    """Include only host files; .env, media, private state and build output stay out."""
    with output.open("xb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as compressed:
        with tarfile.open(fileobj=compressed, mode="w") as tar:
            for name in FILES:
                payload = (root / name).read_bytes()
                info = tarfile.TarInfo(name)
                info.size = len(payload)
                info.mode = 0o644
                info.mtime = 0
                tar.addfile(info, io.BytesIO(payload))
    if output.stat().st_size > MAX_BUNDLE_BYTES:
        output.unlink()
        raise ValueError("Pacote de deployment acima do limite.")
    return sha256(output)

def extract(bundle, destination, expected_digest, file_hashes):
    """Verify signed digest and exact allowlist before writing a new install."""
    if bundle.stat().st_size > MAX_BUNDLE_BYTES or sha256(bundle) != expected_digest:
        raise ValueError("Hash ou tamanho do pacote de deployment inválido.")
    contents = {}
    total = 0
    with tarfile.open(bundle, mode="r:gz") as tar:
        for member in tar:
            if member.name not in FILES or member.name in contents or not member.isfile() or member.size > MAX_BUNDLE_BYTES:
                raise ValueError("Entrada inesperada ou insegura no pacote de deployment.")
            total += member.size
            if total > MAX_BUNDLE_BYTES:
                raise ValueError("Conteúdo do pacote de deployment acima do limite.")
            stream = tar.extractfile(member)
            if stream is None:
                raise ValueError("Entrada ilegível no pacote de deployment.")
            payload = stream.read(member.size + 1)
            if len(payload) != member.size:
                raise ValueError("Entrada truncada no pacote de deployment.")
            contents[member.name] = payload
    if set(contents) != set(FILES):
        raise ValueError("Pacote de deployment incompleto.")
    for name, expected in file_hashes.items():
        if name not in contents or hashlib.sha256(contents[name]).hexdigest() != expected:
            raise ValueError("Arquivo de configuração divergente: " + name)
    destination.mkdir(parents=True, exist_ok=False)
    for name, payload in contents.items():
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(create(ROOT, args.output))
