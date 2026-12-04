#!/usr/bin/env python3
"""Install a signed F13 release into a NEW Linux Docker host/VM directory."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.request import build_opener, ProxyHandler

import deployment_bundle
import host
import release_monitor
import status_export
import updater

DEPENDENCIES = ("db", "redis", "serverless-redis-http", "caddy")
MIN_FREE_GIB = {True: 4, False: 8}
MIN_RAM_GIB = {True: 2, False: 6}

def run(*args, cwd, capture=False, timeout=1800):
    result = subprocess.run(args, cwd=cwd, check=True, timeout=timeout, text=True,
                            stdout=subprocess.PIPE if capture else None)
    return result.stdout if capture else None

def preflight(target, lite):
    info = json.loads(run("docker", "info", "--format", "{{json .}}", cwd=target.parent, capture=True, timeout=30))
    arch = {"x86_64":"amd64", "amd64":"amd64", "aarch64":"arm64", "arm64":"arm64"}.get(info.get("Architecture"))
    if info.get("OSType") != "linux" or not arch:
        raise RuntimeError("Instalação exige daemon Docker Linux AMD64 ou ARM64.")
    version = run("docker", "compose", "version", "--short", cwd=target.parent, capture=True, timeout=30)
    if host.compose_version(version) < host.MIN_COMPOSE:
        raise RuntimeError("Docker Compose >= 2.24.4 necessário.")
    if info.get("MemTotal", 0) < MIN_RAM_GIB[lite] * 2**30:
        raise RuntimeError("RAM do daemon insuficiente para o perfil escolhido.")
    if shutil.disk_usage(target.parent).free < MIN_FREE_GIB[lite] * 2**30:
        raise RuntimeError("Espaço livre insuficiente para instalar o perfil escolhido.")
    docker_root = Path(info.get("DockerRootDir") or "/missing-docker-root")
    if docker_root.is_dir() and shutil.disk_usage(docker_root).free < MIN_FREE_GIB[lite] * 2**30:
        raise RuntimeError("Espaço livre insuficiente no armazenamento do daemon Docker.")
    return "linux/" + arch

def compose(target, lite, override):
    args = ["docker", "compose", "--project-directory", str(target), "--env-file", str(target / ".env"),
            "-f", str(target / "docker-compose.yml")]
    if lite:
        args += ["-f", str(target / "deploy/mobile/compose.lite.yml")]
    return args + ["-f", str(override)]

def prepare_directory(target, bundle, data, key, lan_ip, lite, https_port=443):
    marker = {"commit": data["commit"], "bundleDigest": data["bundleDigest"],
              "lanHost": lan_ip, "httpsPort": https_port, "lite": lite}
    if target.exists():
        if not target.is_dir() or not (target / ".cut-editor/install-pending.json").is_file():
            raise RuntimeError("Diretório de instalação já existe e não pertence a uma instalação pendente.")
        if json.loads((target / ".cut-editor/install-pending.json").read_text()) != marker:
            raise RuntimeError("Instalação pendente pertence a outra release, perfil ou endereço LAN.")
        if (target / ".cut-editor/trusted-release.pem").read_bytes() != key.read_bytes():
            raise RuntimeError("Chave pública da instalação pendente difere.")
        if host.configured_host(target / ".env") != lan_ip:
            raise RuntimeError("Endereço LAN da instalação pendente difere.")
        if host.configured_https_port(target / ".env") != https_port:
            raise RuntimeError("Porta HTTPS da instalação pendente difere.")
        with tempfile.TemporaryDirectory() as directory:
            reference = Path(directory) / "reference"
            deployment_bundle.extract(bundle, reference, data["bundleDigest"], data["files"])
            for name in deployment_bundle.FILES:
                if (target / name).read_bytes() != (reference / name).read_bytes():
                    raise RuntimeError("Arquivo da instalação pendente foi alterado: " + name)
        return
    with tempfile.TemporaryDirectory(prefix=".cut-editor-install-", dir=target.parent) as directory:
        staged = Path(directory) / "payload"
        deployment_bundle.extract(bundle, staged, data["bundleDigest"], data["files"])
        if not host.create_env(lan_ip, staged / ".env", https_port):
            raise RuntimeError("Configuração inicial já existe.")
        state = staged / ".cut-editor"
        state.mkdir(mode=0o700)
        shutil.copyfile(key, state / "trusted-release.pem")
        (state / "trusted-release.pem").chmod(0o600)
        if lite:
            (state / "mobile-lite").touch(mode=0o600)
        release_monitor.save_state(state / "install-pending.json", marker)
        staged.rename(target)

def configure_openrc_boot(target):
    if target != Path("/opt/cut-editor"):
        raise ValueError("Boot OpenRC automático exige --target /opt/cut-editor.")
    if not Path("/sbin/openrc-run").is_file() or not shutil.which("rc-update"):
        raise RuntimeError("Boot automático solicitado, mas OpenRC não está disponível neste host.")
    source = target / "deploy/mobile/cut-editor.openrc"
    contents = source.read_text().replace("@CUT_EDITOR_ROOT@", str(target))
    destination = Path("/etc/init.d/cut-editor")
    if destination.exists() and destination.read_text() != contents:
        raise RuntimeError("Serviço OpenRC cut-editor existente difere; configure-o manualmente.")
    if not destination.exists():
        destination.write_text(contents)
        destination.chmod(0o755)
    run("rc-update", "add", "cut-editor", "default", cwd=target, timeout=30)

def start_openrc_for_current_boot(target, active):
    try:
        configure_openrc_boot(target)
        # Registration alone starts the service only on the next boot. Mark it
        # running now so OpenRC invokes stop() on the first shutdown too.
        run("rc-service", "cut-editor", "start", cwd=target, timeout=180)
    except Exception:
        active.unlink(missing_ok=True)
        raise

def install(manifest, signature, bundle, key, target, lan_ip, lite, enable_boot=False, https_port=443):
    if not target.is_absolute() or target == Path("/") or target.is_symlink():
        raise ValueError("Informe um diretório absoluto de instalação que não seja symlink.")
    if enable_boot and (target != Path("/opt/cut-editor") or os.geteuid() != 0 or
                        not Path("/sbin/openrc-run").is_file() or not shutil.which("rc-update")):
        raise RuntimeError("--enable-boot exige root, OpenRC e --target /opt/cut-editor.")
    manifest, signature, bundle, key = (path.resolve() for path in (manifest, signature, bundle, key))
    lan_ip = host.lan_host(lan_ip)
    https_port = host.https_port(https_port)
    data = updater.verify_signature(manifest, signature, key)
    if not data.get("bundleDigest"):
        raise ValueError("Release não inclui pacote de deployment assinado.")
    if (target / ".cut-editor/active.json").exists():
        raise RuntimeError("Instalação já ativa. Use o atualizador, não o instalador inicial.")
    platform = preflight(target, lite)
    if platform not in data["platforms"]:
        raise RuntimeError("Release não suporta a arquitetura deste daemon.")
    prepare_directory(target, bundle, data, key, lan_ip, lite, https_port)
    state = target / ".cut-editor"
    images = {service: data["images"][updater.MAP[service]] for service in updater.selected(lite)}
    override = state / "active-compose.json"
    updater.image_override(override, images)
    (target / ".cut-editor-status").mkdir(mode=0o755, exist_ok=True)
    args = compose(target, lite, override)
    run(*args, "config", "--quiet", cwd=target, timeout=30)
    for image in sorted(set(images.values())):
        run("docker", "pull", "--platform", platform, image, cwd=target)
        inspect = json.loads(run("docker", "image", "inspect", image, cwd=target, capture=True, timeout=30))[0]
        if inspect.get("Os") + "/" + inspect.get("Architecture") != platform or image not in inspect.get("RepoDigests", []):
            raise RuntimeError("Imagem da release não corresponde ao digest/arquitetura: " + image)
    run(*args, "pull", *DEPENDENCIES, cwd=target)
    services = [*DEPENDENCIES, *updater.selected(lite)]
    run(*args, "up", "-d", "--no-build", "--pull", "never", "--wait", "--wait-timeout", "600" if lite else "900",
        *services, cwd=target, timeout=960)
    run(*args, "exec", "-T", "web", "node", "-e",
        "fetch('http://127.0.0.1:3000/api/health').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))",
        cwd=target, timeout=30)
    run(*args, "exec", "-T", "mcp-http", "bun", "-e",
        "fetch('http://127.0.0.1:3101/health').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))",
        cwd=target, timeout=30)
    if not lite:
        run(*args, "exec", "-T", "web", "node", "-e",
            "Promise.all(['http://local-ai:8080/health','http://parakeet:8707/health'].map(u=>fetch(u))).then(rs=>process.exit(rs.every(r=>r.ok)?0:1)).catch(()=>process.exit(1))",
            cwd=target, timeout=30)
    run(*args, "exec", "-T", "caddy", "caddy", "validate", "--config", "/etc/caddy/Caddyfile", "--adapter", "caddyfile",
        cwd=target, timeout=30)
    opener = build_opener(ProxyHandler({}))
    with opener.open("http://127.0.0.1:3100/api/health", timeout=15) as response:
        if response.status != 200:
            raise RuntimeError("Interface não respondeu ao healthcheck HTTP.")
    active = state / "active.json"
    release_monitor.save_state(active, {
        "commit": data["commit"], "sequence": data["sequence"], "lite": lite,
        "httpsPort": https_port,
        "dataSchema": data["dataSchema"], "overrideHash": updater.digest(override),
        "installedAt": updater.now()})
    if enable_boot:
        start_openrc_for_current_boot(target, active)
    (state / "install-pending.json").unlink()
    status_export.export(state, directory=target / ".cut-editor-status")
    print("Cut Editor instalado; confirme as portas encaminhadas e o acesso por outro aparelho da LAN.")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--signature", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--trusted-key", type=Path, required=True)
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--lan-host", required=True, help="IPv4 do Linux host ou do telefone com portas encaminhadas")
    parser.add_argument("--https-port", type=host.https_port, default=443,
                        help="Porta HTTPS externa; use 8443 no Android sem root")
    parser.add_argument("--lite", action="store_true")
    parser.add_argument("--enable-boot", action="store_true", help="Ativa o serviço OpenRC no Linux guest")
    args = parser.parse_args()
    install(args.manifest, args.signature, args.bundle, args.trusted_key, args.target,
            args.lan_host, args.lite, args.enable_boot, args.https_port)

if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as exc:
        print("Instalação interrompida:", str(exc), file=sys.stderr)
        sys.exit(1)
