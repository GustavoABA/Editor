#!/usr/bin/env python3
"""Offline backup of Compose-owned volumes and configuration. Does not restore."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import PurePosixPath

import updater

REQUIRED = {"postgres_data","lan_sync_data","automation_data","render_jobs_v2","caddy_data","caddy_config"}
CONFIGS = (".env","docker-compose.yml","Caddyfile","deploy/mobile/compose.lite.yml")
EVOLUTION_PROJECT = "cut-editor-evolution"
EVOLUTION_REQUIRED = {"instances", "database", "redis"}
EVOLUTION_ENV_ARCHIVE = "config-evolution.env"
SAFE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,180}")

def safe_name(value):
    if not isinstance(value,str) or not SAFE.fullmatch(value):
        raise ValueError("Nome de volume/arquivo inválido.")
    return value

def verify_archive(archive):
    """Read every archived byte and reject paths unsafe for a later restore."""
    try:
        with tarfile.open(archive, mode="r:*") as source:
            count = 0
            for member in source:
                name = PurePosixPath(member.name)
                if (name.is_absolute() or ".." in name.parts or
                    not (member.isfile() or member.isdir() or member.issym() or member.islnk())):
                    raise ValueError("Entrada insegura no backup: " + member.name)
                if member.issym() or member.islnk():
                    target = PurePosixPath(member.linkname)
                    if target.is_absolute() or ".." in target.parts:
                        raise ValueError("Link inseguro no backup: " + member.name)
                if member.isfile():
                    contents = source.extractfile(member)
                    if contents is None:
                        raise ValueError("Arquivo ilegível no backup: " + member.name)
                    with contents:
                        while contents.read(1024 * 1024):
                            pass
                count += 1
            if not count:
                raise ValueError("Arquivo de volume vazio no backup.")
    except (tarfile.TarError, EOFError) as exc:
        raise ValueError("Arquivo tar corrompido: " + archive.name) from exc

def verify_receipt(receipt):
    if not receipt.is_file():
        raise ValueError("Recibo de backup ausente.")
    data=updater.read(receipt)
    if data.get("schema")!=1 or data.get("complete") is not True:
        raise ValueError("Backup não concluído.")
    files=data.get("files")
    if not isinstance(files,dict) or not files:
        raise ValueError("Backup sem arquivos.")
    for name,expected in files.items():
        p=receipt.parent/safe_name(name)
        if p.is_symlink() or not p.is_file() or updater.digest(p)!=expected:
            raise ValueError("Backup ausente ou corrompido: "+name)
    volumes=data.get("volumes")
    if not isinstance(volumes,dict) or not REQUIRED.issubset(volumes):
        raise ValueError("Volumes essenciais ausentes do backup.")
    if any(name not in files for name in volumes.values()):
        raise ValueError("Arquivo de volume não registrado.")
    for name in volumes.values():
        verify_archive(receipt.parent / name)
    if not {"config-env","config-docker-compose.yml","config-Caddyfile","config-compose.lite.yml"}.issubset(files):
        raise ValueError("Configuração incompleta.")
    modules = data.get("modules", {})
    if not isinstance(modules, dict) or set(modules) - {"evolution"}:
        raise ValueError("Módulos do backup inválidos.")
    if "evolution" in modules:
        module = modules["evolution"]
        expected = {name: "evolution-volume-" + name + ".tar" for name in EVOLUTION_REQUIRED}
        if (not isinstance(module, dict) or module.get("project") != EVOLUTION_PROJECT
            or module.get("volumes") != expected or module.get("env") != EVOLUTION_ENV_ARCHIVE
            or not (set(expected.values()) | {EVOLUTION_ENV_ARCHIVE}).issubset(files)):
            raise ValueError("Backup da Evolution incompleto.")
        for name in expected.values():
            verify_archive(receipt.parent / name)
    elif EVOLUTION_ENV_ARCHIVE in files or any(name.startswith("evolution-volume-") for name in files):
        raise ValueError("Backup da Evolution sem registro no recibo.")
    return data

def require_stopped(project):
    if updater.run("docker","ps","-q","--filter","label=com.docker.compose.project="+project,capture=True,timeout=30).strip():
        raise RuntimeError("Pare todos os containers do projeto antes do backup offline: "+project)

def require_unused(volume):
    if updater.run("docker","ps","-q","--filter","volume="+volume,capture=True,timeout=30).strip():
        raise RuntimeError("Volume ainda em uso: "+volume)

def volume_labels(volume):
    info = json.loads(updater.run("docker","volume","inspect",volume,capture=True,timeout=30))[0]
    return info.get("Labels") or {}

def evolution_volumes():
    env = updater.STATE/"modules"/"evolution.env"
    names = updater.run("docker","volume","ls","-q","--filter",
        "label=com.docker.compose.project="+EVOLUTION_PROJECT,capture=True,timeout=30).split()
    if not names and not env.exists() and not env.is_symlink():
        return None, {}
    require_stopped(EVOLUTION_PROJECT)
    if env.is_symlink() or not env.is_file():
        raise RuntimeError("Configuração da Evolution ausente ou inválida; backup interrompido.")
    volumes = {}
    for raw_name in names:
        name = safe_name(raw_name)
        labels = volume_labels(name)
        logical = labels.get("com.docker.compose.volume")
        if (labels.get("com.docker.compose.project") != EVOLUTION_PROJECT
            or logical not in EVOLUTION_REQUIRED or logical in volumes):
            raise RuntimeError("Volume inesperado ou ambíguo no projeto Evolution: "+name)
        require_unused(name)
        volumes[logical] = name
    if set(volumes) != EVOLUTION_REQUIRED:
        raise RuntimeError("Volumes da Evolution incompletos; backup interrompido.")
    return env, volumes

def backup(destination,lite):
    if updater.JOURNAL.exists():
        raise RuntimeError("Recupere a transação anterior antes do backup.")
    args=updater.compose(lite,updater.active_override(lite))
    config=json.loads(updater.run(*args,"config","--format","json",capture=True,timeout=30))
    project=safe_name(config["name"])
    require_stopped(project)
    evolution_env, evolution = evolution_volumes()
    db_ids=updater.run(*args,"ps","-a","-q","db",capture=True,timeout=30).split()
    if len(db_ids)!=1:
        raise RuntimeError("Container DB existente necessário para usar seu tar local.")
    helper=json.loads(updater.run("docker","inspect",db_ids[0],capture=True,timeout=30))[0]["Image"]
    if not re.fullmatch(r"sha256:[0-9a-f]{64}",helper):
        raise ValueError("Imagem auxiliar inválida.")
    existing=set(updater.run("docker","volume","ls","-q",capture=True,timeout=30).split())
    volumes={}
    for logical,definition in config["volumes"].items():
        name=safe_name(definition["name"])
        if name not in existing:
            continue
        if volume_labels(name).get("com.docker.compose.project")!=project:
            raise RuntimeError("Volume não pertence ao projeto: "+name)
        require_unused(name)
        volumes[safe_name(logical)]=name
    if not REQUIRED.issubset(volumes):
        raise RuntimeError("Volumes essenciais ausentes. Verifique instalação e nome Compose.")
    # Fresh, private directory; do not overwrite a previous backup.
    destination.mkdir(mode=0o700,parents=False,exist_ok=False)
    files = {}

    def copy_config(source, filename):
        target = destination/filename
        with source.open("rb") as original, target.open("xb") as output:
            target.chmod(0o600)
            shutil.copyfileobj(original, output)
            output.flush()
            os.fsync(output.fileno())
        files[filename] = updater.digest(target)

    def archive_volumes(selected, prefix):
        archives = {}
        for logical,volume in sorted(selected.items()):
            require_unused(volume)
            target=destination/(prefix+logical+".tar")
            print("Arquivando:",prefix+logical,flush=True)
            with target.open("xb") as output:
                target.chmod(0o600)
                subprocess.run(["docker","run","--rm","--pull","never","--network","none",
                    "--read-only","--user","0:0","--entrypoint","tar",
                    "--mount","type=volume,src="+volume+",dst=/backup,readonly",
                    helper,"-C","/backup","-cf","-","."],stdout=output,check=True,timeout=14400)
                output.flush()
                os.fsync(output.fileno())
            verify_archive(target)
            files[target.name]=updater.digest(target)
            archives[logical]=target.name
        return archives

    for name in CONFIGS:
        copy_config(updater.ROOT/name, "config-env" if name==".env" else "config-"+Path(name).name)
    if evolution_env is not None:
        copy_config(evolution_env, EVOLUTION_ENV_ARCHIVE)
    archives = archive_volumes(volumes, "volume-")
    modules = {}
    if evolution_env is not None:
        modules["evolution"] = {"project": EVOLUTION_PROJECT, "env": EVOLUTION_ENV_ARCHIVE,
            "volumes": archive_volumes(evolution, "evolution-volume-")}
    receipt=destination/"receipt.json"
    updater.write(receipt,{"schema":1,"complete":True,"project":project,"files":files,"volumes":archives,
        "modules": modules, "createdAt":datetime.now(timezone.utc).isoformat()})
    verify_receipt(receipt)
    print("Backup offline criado e hashes verificados:",receipt)
    print("Restauração real ainda deve ser ensaiada em host descartável.")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("destination",type=Path)
    p.add_argument("--lite",action="store_true")
    p.add_argument("--maintenance-confirmed",action="store_true")
    a=p.parse_args()
    if not a.maintenance_confirmed: p.error("Feche todos os clientes, finalize jobs, sincronize projetos e pare o stack primeiro.")
    with updater.lock():
        backup(a.destination.resolve(),a.lite)

if __name__=="__main__":
    try:
        main()
    except (RuntimeError,ValueError,OSError,subprocess.SubprocessError) as exc:
        print("Backup interrompido:",type(exc).__name__,str(exc),file=sys.stderr)
        sys.exit(1)
