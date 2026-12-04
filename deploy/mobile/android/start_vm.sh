#!/usr/bin/env bash
set -euo pipefail
umask 077

# Prototype launcher for Termux on ARM64 Android. The VM owns the only Docker
# socket; QEMU forwards only the Cut Editor application ports to the phone.
action="${1:-}"
assets="${2:-}"
if [[ ! "$action" =~ ^(start|stop|force-stop|status|console)$ || -z "$assets" ]]; then
  echo 'Usage: start_vm.sh start|stop|force-stop|status|console ASSET_DIRECTORY' >&2
  exit 2
fi
assets="$(cd "$assets" && pwd)"
pidfile="$assets/qemu.pid"
serial="$assets/serial.log"

running() {
  [[ -f "$pidfile" ]] || return 1
  local pid
  pid="$(cat "$pidfile")"
  [[ "$pid" =~ ^[0-9]+$ ]] || return 1
  kill -0 "$pid" 2>/dev/null || return 1
  ps -p "$pid" -o args= 2>/dev/null | grep -Fq -- "$assets/rootfs.img"
}

wait_for_exit() {
  local seconds="$1"
  for (( attempt=0; attempt<seconds*2; attempt++ )); do
    if ! running; then
      rm -f "$pidfile"
      return 0
    fi
    sleep 0.5
  done
  return 1
}

case "$action" in
  status)
    if running; then
      printf 'VM ativa (PID %s). Console: %s\n' "$(cat "$pidfile")" "$serial"
    else
      echo 'VM parada'
      exit 1
    fi
    exit 0
    ;;
  console)
    if ! running; then echo 'VM não está ativa.' >&2; exit 1; fi
    command -v socat >/dev/null || { echo 'Instale socat para abrir o console.' >&2; exit 2; }
    exec socat -,raw,echo=0 "UNIX-CONNECT:$assets/serial.sock"
    ;;
  stop)
    if ! running; then
      echo 'VM já está parada'
      rm -f "$pidfile"
      exit 0
    fi
    stop_timeout="${CUT_EDITOR_VM_STOP_TIMEOUT_SEC:-90}"
    if ! [[ "$stop_timeout" =~ ^[0-9]+$ ]] || (( stop_timeout < 5 || stop_timeout > 300 )); then
      echo 'CUT_EDITOR_VM_STOP_TIMEOUT_SEC must be 5..300.' >&2
      exit 2
    fi
    command -v python3 >/dev/null || { echo 'Instale Python no Termux para desligar o guest com segurança.' >&2; exit 2; }
    if [[ ! -S "$assets/agent.sock" ]] || ! python3 - "$assets/agent.sock" <<'PY'
import json
import secrets
import socket
import sys
import time

nonce = secrets.randbits(63)
with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
    connection.settimeout(5)
    connection.connect(sys.argv[1])
    command = {"execute": "guest-sync-delimited", "arguments": {"id": nonce}}
    connection.sendall(b"\xff" + json.dumps(command).encode() + b"\n")
    deadline = time.monotonic() + 5
    received = b""
    while time.monotonic() < deadline:
        block = connection.recv(4096)
        if not block:
            raise RuntimeError("Guest Agent closed its channel")
        received = (received + block)[-65536:]
        marker = received.rfind(b"\xff")
        if marker >= 0 and b"\n" in received[marker + 1:]:
            reply = json.loads(received[marker + 1:].split(b"\n", 1)[0])
            if reply.get("return") == nonce:
                break
    else:
        raise RuntimeError("Guest Agent did not synchronize")
    shutdown = {"execute": "guest-shutdown", "arguments": {"mode": "powerdown"}}
    connection.sendall(json.dumps(shutdown).encode() + b"\n")
PY
    then
      echo 'Agente do guest indisponível. Tente novamente ou use force-stop como último recurso.' >&2
      exit 1
    fi
    if ! wait_for_exit "$stop_timeout"; then
      echo 'Guest não desligou no prazo. Consulte o console antes de usar force-stop.' >&2
      exit 1
    fi
    echo 'VM desligada pelo guest; disco persistente preservado.'
    exit 0
    ;;
  force-stop)
    if ! running; then
      rm -f "$pidfile"
      echo 'VM já está parada'
      exit 0
    fi
    pid="$(cat "$pidfile" 2>/dev/null || true)"
    if [[ "$pid" =~ ^[0-9]+$ ]] && kill -0 "$pid" 2>/dev/null; then
      kill "$pid"
    fi
    if ! wait_for_exit 30; then
      echo 'QEMU não encerrou após SIGTERM; disco pode estar em uso.' >&2
      exit 1
    fi
    echo 'QEMU interrompido sem desligamento do guest; verifique os dados antes de reutilizar.'
    exit 0
    ;;
esac

if [[ "$(uname -m)" != aarch64 && "$(uname -m)" != arm64 ]]; then
  echo 'O iniciador requer um host Android/Linux ARM64.' >&2
  exit 2
fi
command -v qemu-system-aarch64 >/dev/null || {
  echo 'Instale o pacote QEMU ARM64 do Termux antes de iniciar a VM.' >&2
  exit 2
}
for name in rootfs.img vmlinuz-virt initramfs-virt; do
  [[ -s "$assets/$name" ]] || { echo "Asset ausente: $name" >&2; exit 2; }
done
if running; then
  echo 'VM já está ativa.'
  exit 0
fi
rm -f "$pidfile" "$assets/monitor.sock" "$assets/serial.sock" "$assets/agent.sock"
vm_ram="${CUT_EDITOR_VM_RAM_MB:-3072}"
vm_cpus="${CUT_EDITOR_VM_CPUS:-2}"
if ! [[ "$vm_ram" =~ ^[0-9]+$ && "$vm_cpus" =~ ^[0-9]+$ ]] ||
   (( vm_ram < 2048 || vm_ram > 65536 || vm_cpus < 1 || vm_cpus > 16 )); then
  echo 'CUT_EDITOR_VM_RAM_MB must be 2048..65536; CUT_EDITOR_VM_CPUS must be 1..16.' >&2
  exit 2
fi
mode="${CUT_EDITOR_VM_ACCEL:-auto}"
if [[ "$mode" != auto && "$mode" != kvm && "$mode" != tcg ]]; then
  echo 'CUT_EDITOR_VM_ACCEL must be auto, kvm or tcg.' >&2
  exit 2
fi
if [[ "$mode" == auto ]]; then
  if [[ -r /dev/kvm && -w /dev/kvm ]]; then mode=kvm; else mode=tcg; fi
fi
launch() {
  local selected="$1"
  local cpu_args
  if [[ "$selected" == kvm ]]; then
    cpu_args=(-accel kvm -cpu host)
  else
    cpu_args=(-accel tcg,thread=multi -cpu cortex-a57)
  fi
  qemu-system-aarch64 \
    -name cut-editor-guest -machine virt "${cpu_args[@]}" \
    -smp "$vm_cpus" -m "$vm_ram" \
    -kernel "$assets/vmlinuz-virt" -initrd "$assets/initramfs-virt" \
    -append 'console=ttyAMA0 root=/dev/vda rw modules=ext4 quiet' \
    -drive "if=none,id=hd0,format=raw,file=$assets/rootfs.img" \
    -device virtio-blk-pci,drive=hd0,romfile= \
    -netdev 'user,id=n0,hostfwd=tcp:0.0.0.0:3100-:3100,hostfwd=tcp:0.0.0.0:3101-:3101,hostfwd=tcp:0.0.0.0:8443-:8443' \
    -device virtio-net-pci,netdev=n0,romfile= \
    -display none \
    -chardev "socket,id=serial0,path=$assets/serial.sock,server=on,wait=off,logfile=$serial,logappend=on" \
    -serial chardev:serial0 \
    -chardev "socket,id=qga0,path=$assets/agent.sock,server=on,wait=off" \
    -device virtio-serial-pci,id=virtio-serial0,romfile= \
    -device virtserialport,chardev=qga0,name=org.qemu.guest_agent.0 \
    -monitor "unix:$assets/monitor.sock,server=on,wait=off" \
    -pidfile "$pidfile" -daemonize
}
if ! launch "$mode"; then
  if [[ "${CUT_EDITOR_VM_ACCEL:-auto}" != auto || "$mode" != kvm ]]; then
    exit 1
  fi
  echo 'KVM falhou no início; repetindo uma vez com TCG.' >&2
  rm -f "$pidfile" "$assets/monitor.sock"
  launch tcg
fi
if ! running; then
  echo "QEMU saiu antes do boot; consulte $serial" >&2
  exit 1
fi
printf 'VM iniciada. Porta HTTP 3100, MCP 3101 e HTTPS 8443 no telefone. Console: %s\n' "$serial"
