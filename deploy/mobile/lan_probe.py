#!/usr/bin/env python3
"""Run this from a second device on the LAN to verify forwarded VM ports."""
import argparse
import ipaddress
import json
from pathlib import Path
import ssl
from urllib.request import build_opener, HTTPSHandler, ProxyHandler

def probe(address, ca, opener=None, https_port=443):
    try:
        ip = ipaddress.IPv4Address(address)
    except ipaddress.AddressValueError:
        raise ValueError("Informe um IPv4 da LAN.") from None
    if ip.is_loopback or ip.is_unspecified or ip.is_link_local or ip.is_multicast:
        raise ValueError("Informe um IPv4 alcançável pela LAN, não localhost ou IP interno da VM.")
    if type(https_port) is not int or not 1 <= https_port <= 65535 or https_port in (3100, 3101):
        raise ValueError("Porta HTTPS inválida.")
    address = str(ip)
    if not ca.is_file():
        raise ValueError("Forneça a CA local do Caddy com --ca.")
    if opener is None:
        context = ssl.create_default_context(cafile=str(ca))
        opener = build_opener(ProxyHandler({}), HTTPSHandler(context=context))
    urls = {
        "editorHttp": f"http://{address}:3100/api/health",
        "mcpHttp": f"http://{address}:3101/health",
        "editorHttps": f"https://{address}{':' + str(https_port) if https_port != 443 else ''}/api/health",
    }
    for name, url in urls.items():
        with opener.open(url, timeout=15) as response:
            if response.status != 200:
                raise RuntimeError(f"{name} respondeu HTTP {response.status}.")
    return {"address": address, "checks": {name: "ok" for name in urls}}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", required=True, help="IPv4 Wi-Fi do telefone/host, não o IP interno da VM")
    parser.add_argument("--ca", type=Path, required=True, help="Certificado root.crt da CA local Caddy")
    parser.add_argument("--https-port", type=int, default=443, help="Porta HTTPS externa; padrão 443")
    args = parser.parse_args()
    print(json.dumps(probe(args.host, args.ca, https_port=args.https_port), ensure_ascii=False))

if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, OSError) as exc:
        parser_message = str(exc)
        raise SystemExit("Probe LAN falhou: " + parser_message)
