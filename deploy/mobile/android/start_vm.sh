#!/usr/bin/env bash
set -euo pipefail
umask 077

# Prototype launcher for Termux on ARM64 Android. The VM owns the only Docker
# socket; QEMU forwards only the Cut Editor application ports to the phone.
action="${1:-}"
assets="${2:-}"
if [[ ! "$action" =~ ^(start|stop|status)$ || -z "$assets" ]]; then
  echo 'Usage: start_vm.sh start|stop|status ASSET_DIRECTORY' >&2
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
  ps -p "$pid" -o args= 2>/dev/null | grep -Fq 'qemu-system-aarch64'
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
  stop)
    if ! running; then
      echo 'VM já está parada'
      exit 0
    fi
    kill "$(cat "$pidfile")"
    rm -f "$pidfile"
    echo 'VM encerrada; disco persistente preservado.'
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
rm -f "$pidfile" "$assets/monitor.sock"
vm_ram="${CUT_EDITOR_VM_RAM_MB:-3072}"
vm_cpus="${CUT_EDITOR_VM_CPUS:-2}"
if ! [[ "$vm_ram" =~ ^[0-9]+$ && "$vm_cpus" =~ ^[0-9]+$ ]] ||
   (( vm_ram < 2048 || vm_ram > 65536 || vm_cpus < 1 || vm_cpus > 16 )); then
  echo 'CUT_EDITOR_VM_RAM_MB must be 2048..65536; CUT_EDITOR_VM_CPUS must be 1..16.' >&2
  exit 2
fi
if [[ -r /dev/kvm && -w /dev/kvm ]]; then
  accel=(-accel kvm -cpu host)
else
  accel=(-accel tcg,thread=multi -cpu cortex-a57)
fi

qemu-system-aarch64 \
  -name cut-editor-guest -machine virt "${accel[@]}" \
  -smp "$vm_cpus" -m "$vm_ram" \
  -kernel "$assets/vmlinuz-virt" -initrd "$assets/initramfs-virt" \
  -append 'console=ttyAMA0 root=/dev/vda rw modules=ext4 quiet' \
  -drive "if=none,id=hd0,format=raw,file=$assets/rootfs.img" \
  -device virtio-blk-pci,drive=hd0,romfile= \
  -netdev 'user,id=n0,hostfwd=tcp:0.0.0.0:3100-:3100,hostfwd=tcp:0.0.0.0:3101-:3101,hostfwd=tcp:0.0.0.0:8443-:8443' \
  -device virtio-net-pci,netdev=n0,romfile= \
  -display none -serial "file:$serial" \
  -monitor "unix:$assets/monitor.sock,server=on,wait=off" \
  -pidfile "$pidfile" -daemonize
if ! running; then
  echo "QEMU saiu antes do boot; consulte $serial" >&2
  exit 1
fi
printf 'VM iniciada. Porta HTTP 3100, MCP 3101 e HTTPS 8443 no telefone. Console: %s\n' "$serial"
