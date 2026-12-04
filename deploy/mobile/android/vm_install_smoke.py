#!/usr/bin/env python3
"""Drive a disposable guest's private serial console for the CI install smoke."""

import pathlib
import re
import socket
import sys
import time


def main() -> int:
    assets = pathlib.Path(sys.argv[1])
    log = (assets / "serial.log").read_text(errors="replace")
    found = re.search(r"guest root password \(shown once\): ([0-9a-f]{32})", log)
    if not found:
        raise RuntimeError("First-boot console password was not generated")
    password = found.group(1)

    client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    client.connect(str(assets / "serial.sock"))
    client.settimeout(5)
    received = bytearray()

    def expect(marker: bytes, seconds: int, *, fail_on_prompt: bool = False) -> None:
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            try:
                received.extend(client.recv(4096))
            except socket.timeout:
                continue
            if marker in received:
                received.clear()
                return
            if fail_on_prompt and b"# " in received:
                break
            del received[:-16384]
        excerpt = bytes(received[-4000:]).decode(errors="replace").replace(password, "[redacted]")
        raise RuntimeError(f"Guest did not reach {marker!r}: {excerpt}")

    try:
        client.sendall(b"\n")
        expect(b"login:", 30)
        client.sendall(b"root\n")
        expect(b"Password:", 30)
        client.sendall(password.encode() + b"\n")
        expect(b"# ", 30)
        client.sendall(b"stty -echo\n")
        expect(b"# ", 30)

        files = (
            "cut-editor-installer.pyz",
            "cut-editor-deploy.tar.gz",
            "cut-editor-stable.json",
            "cut-editor-stable.sig",
            "trusted.pem",
        )
        fetch = "; ".join(
            f"curl -fsS --retry 8 --retry-delay 2 http://10.0.2.2:8765/{name} -o {name}"
            for name in files
        )
        command = (
            "sh -c 'set -e; mkdir -p /root/release; cd /root/release; "
            + fetch
            + "; python3 cut-editor-installer.pyz --manifest cut-editor-stable.json "
            "--signature cut-editor-stable.sig --bundle cut-editor-deploy.tar.gz "
            "--trusted-key trusted.pem --target /opt/cut-editor --lan-host 192.168.1.20 "
            "--https-port 8443 --lite --enable-boot' "
            "&& echo CUT_EDITOR_GUEST_INSTALL_OK\n"
        )
        client.sendall(command.encode())
        expect(b"CUT_EDITOR_GUEST_INSTALL_OK", 2700, fail_on_prompt=True)
        print("Signed Cut Editor Lite installation succeeded inside the ARM64 guest.")
    finally:
        client.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
