#!/usr/bin/env python3
"""Host-only bootstrap for a compatible Linux Docker installation (F13-A/D).
Never source .env, expose Docker socket, or delete volumes.
"""
import argparse
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import updater
import status_export

ROOT = Path(__file__).resolve().parents[2]
MIN_COMPOSE = (2, 24, 4)

def compose_version(value):
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)(?:[-+][A-Za-z0-9._-]+)?", value.strip())
    if not match:
        raise RuntimeError("Não foi possível identificar a versão do Docker Compose.")
    return tuple(int(part) for part in match.groups())

def docker(*args, capture=False):
    return subprocess.run(["docker", *args], cwd=ROOT, check=True,
                          text=True, capture_output=capture).stdout if capture else subprocess.run(["docker", *args], cwd=ROOT, check=True).returncode

def lan_host(explicit=None):
    if explicit:
        try:
            ip = ipaddress.ip_address(explicit)
            if ip.version == 4 and not (ip.is_loopback or ip.is_unspecified or ip.is_multicast or ip.is_link_local):
                return str(ip)
        except ValueError:
            pass
        raise ValueError("Informe um IPv4 LAN válido com --lan-host.")
    # A route lookup is local; this does not send network packets.
    if not shutil.which("ip"):
        raise ValueError("Comando ip ausente. Informe --lan-host.")
    try:
        result = subprocess.run(["ip", "-j", "-4", "route", "get", "1.1.1.1"],
                                check=True, text=True, capture_output=True)
        route = json.loads(result.stdout)[0]
        return lan_host(route.get("prefsrc") or route.get("src") or "invalid")
    except (subprocess.CalledProcessError, ValueError, IndexError, KeyError):
        raise ValueError("Não foi possível determinar o IP LAN. Informe --lan-host.") from None

def https_port(value):
    try:
        port = int(value)
    except (TypeError, ValueError):
        raise ValueError("Informe uma porta HTTPS entre 1 e 65535.") from None
    if isinstance(value, bool) or not 1 <= port <= 65535 or port in (3100, 3101):
        raise ValueError("Informe uma porta HTTPS válida, diferente de 3100 e 3101.")
    return port

def https_url(host, port):
    return "https://" + host + ("" if port == 443 else ":" + str(port))

def preflight():
    if not shutil.which("docker"):
        raise RuntimeError("Docker CLI não encontrado. Instale Docker Engine e Compose no host compatível.")
    info = json.loads(docker("info", "--format", "{{json .}}", capture=True))
    if info.get("OSType") != "linux":
        raise RuntimeError("O daemon precisa executar containers Linux.")
    arch = info.get("Architecture")
    if arch not in ("x86_64", "amd64", "aarch64", "arm64"):
        raise RuntimeError("Arquitetura Docker não suportada: " + str(arch))
    version = docker("compose", "version", "--short", capture=True)
    if compose_version(version) < MIN_COMPOSE:
        raise RuntimeError("Docker Compose >= 2.24.4 é necessário para o perfil Lite.")
    free = shutil.disk_usage(ROOT).free
    print("Docker daemon:", arch, "| Compose:", version.strip(), "| RAM do daemon:",
          round(info.get("MemTotal", 0) / 2**30, 1), "GiB")
    print("Espaço livre no filesystem do projeto:", round(free / 2**30, 1), "GiB")
    print("Confirme também o espaço do armazenamento interno do daemon Docker e o encaminhamento das portas na LAN.")

def env_values(host, port=443):
    port = https_port(port)
    return {
        "BETTER_AUTH_SECRET": secrets.token_hex(32),
        "UPSTASH_REDIS_REST_TOKEN": secrets.token_hex(32),
        "OPENCUT_LAN_SYNC_TOKEN": secrets.token_hex(32),
        "OPENCUT_LAN_HOST": host,
        "CUT_EDITOR_HTTPS_PORT": str(port),
        "NEXT_PUBLIC_SITE_URL": https_url(host, port),
        "FREESOUND_CLIENT_ID": "placeholder",
        "FREESOUND_API_KEY": "placeholder",
        "MARBLE_WORKSPACE_KEY": "placeholder",
    }

def create_env(host, path, port=443):
    # O_EXCL is intentional: existing configuration and secrets are never replaced.
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    try:
        fd = os.open(path, flags, 0o600)
    except FileExistsError:
        return False
    with os.fdopen(fd, "w", encoding="utf-8") as out:
        for k, v in env_values(host, port).items():
            out.write(f"{k}={v}\n")
    return True

def configured_host(path):
    # Read only this simple public setting; don't print or evaluate other keys.
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.fullmatch(r"\s*OPENCUT_LAN_HOST\s*=\s*([^#]+?)\s*(?:#.*)?", line)
        if m:
            return m[1].strip().strip("'\"")
    return None

def configured_https_port(path):
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"\s*CUT_EDITOR_HTTPS_PORT\s*=\s*([^#]+?)\s*(?:#.*)?", line)
        if match:
            return https_port(match[1].strip().strip("'\""))
    return 443

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "init", "start", "stop", "status"))
    parser.add_argument("--lan-host", help="IPv4 do host ou endereço encaminhado da VM")
    parser.add_argument("--https-port", type=https_port, help="Porta HTTPS publicada no host; padrão 443")
    parser.add_argument("--build", action="store_true", help="Somente desenvolvimento: compila imagens localmente")
    parser.add_argument("--lite", action="store_true", help="Inicia apenas serviços essenciais (override experimental)")
    args = parser.parse_args()
    if args.build and args.action != "start":
        parser.error("--build só é válido com start")
    preflight()
    if args.action == "status":
        docker("compose", "ps")
        return
    path = ROOT / ".env"
    if args.action == "init":
        if path.exists():
            print("Configuração existente preservada.")
        else:
            host = lan_host(args.lan_host)
            print("Configuração criada." if create_env(host, path, args.https_port or 443) else "Configuração existente preservada.")
    if args.action == "check" and not path.exists():
        print("Preflight do daemon concluído; execute init para criar .env.")
        return
    if not path.is_file():
        raise RuntimeError("Execute init primeiro; .env não encontrado.")
    host = configured_host(path)
    if not host:
        raise RuntimeError("Defina OPENCUT_LAN_HOST no .env existente.")
    if args.lan_host and host != args.lan_host:
        raise RuntimeError("IP difere do .env existente. Ajuste OPENCUT_LAN_HOST e NEXT_PUBLIC_SITE_URL explicitamente.")
    port = configured_https_port(path)
    if args.https_port and args.https_port != port:
        raise RuntimeError("Porta HTTPS difere do .env existente. Ajuste CUT_EDITOR_HTTPS_PORT e NEXT_PUBLIC_SITE_URL explicitamente.")
    compose = ["compose"]
    if args.lite:
        compose += ["-f", "docker-compose.yml", "-f", "deploy/mobile/compose.lite.yml"]
    docker(*compose, "config", "--quiet")
    if args.action == "stop":
        with updater.lock():
            docker(*compose, "stop", "--timeout", "45")
        print("CUT_EDITOR_COMPOSE_STOP_OK")
        return
    print("LAN HTTP:", "http://" + host + ":3100")
    print("LAN HTTPS:", https_url(host, port), "(CA local precisa ser confiável)")
    if args.action == "start":
        status_export.PUBLIC.mkdir(mode=0o755,exist_ok=True)
        with updater.lock():
            override = updater.active_override(args.lite)
            if override:
                if args.build:
                    raise RuntimeError("Instalação gerenciada: use updater.py, não --build.")
                compose = ["compose", "--project-directory", str(ROOT), "-f", str(ROOT / "docker-compose.yml")]
                if args.lite:
                    compose += ["-f", str(ROOT / "deploy/mobile/compose.lite.yml")]
                compose += ["-f", str(override)]
            options = ["--build"] if args.build else ["--no-build", "--pull", "never"]
            docker(*compose, "up", "-d", *options)
            docker(*compose, "ps")
            status_export.export(updater.STATE)

if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        print("Falha:", exc, file=sys.stderr)
        sys.exit(1)
