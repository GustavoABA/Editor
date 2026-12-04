#!/usr/bin/env bash
set -euo pipefail

# Build a sparse Alpine ARM64 Docker guest on a native ARM64 Linux builder.
# The image has no fixed password and never exposes the Docker API over TCP.
out_dir="${1:?Usage: build_guest.sh OUTPUT_DIRECTORY}"
guest_gib="${ROOTFS_GIB:-10}"
if ! [[ "$guest_gib" =~ ^[0-9]+$ ]] || (( guest_gib < 6 || guest_gib > 64 )); then
  echo 'ROOTFS_GIB must be an integer between 6 and 64' >&2
  exit 2
fi
if [[ "$(docker info --format '{{.Architecture}}')" != arm64 && "$(docker info --format '{{.Architecture}}')" != aarch64 ]]; then
  echo 'Build the guest on a native ARM64 Docker runner' >&2
  exit 2
fi
mkdir -p "$out_dir"
out_dir="$(cd "$out_dir" && pwd)"
if [[ -e "$out_dir/rootfs.img" || -e "$out_dir/rootfs.img.gz" ]]; then
  echo 'Output already contains a guest image; refusing to overwrite it' >&2
  exit 2
fi

docker run --rm -i --platform linux/arm64 \
  -e ROOTFS_GIB="$guest_gib" -e OUT_UID="$(id -u)" -e OUT_GID="$(id -g)" \
  -v "$out_dir:/out" alpine:3.23 sh -se <<'GUEST'
apk add --no-cache e2fsprogs coreutils
root=/rootfs
mkdir -p "$root/etc/apk/keys" "$root/etc/network" "$root/etc/init.d" "$root/etc/docker"
cp -a /etc/apk/keys/. "$root/etc/apk/keys/"
cat > /etc/apk/repositories <<'REPOS'
https://dl-cdn.alpinelinux.org/alpine/v3.23/main
https://dl-cdn.alpinelinux.org/alpine/v3.23/community
REPOS
cp /etc/apk/repositories "$root/etc/apk/repositories"
apk add --root "$root" --initdb --no-cache --repositories-file /etc/apk/repositories \
  alpine-base openrc linux-virt docker docker-cli-compose python3 openssl \
  ca-certificates curl iproute2 iptables ip6tables qemu-guest-agent qemu-guest-agent-openrc

cat > "$root/etc/network/interfaces" <<'NETWORK'
auto lo
iface lo inet loopback
auto eth0
iface eth0 inet dhcp
NETWORK
cat > "$root/etc/fstab" <<'FSTAB'
/dev/vda / ext4 rw,noatime 0 1
FSTAB
# Android often has no resolv.conf for QEMU slirp to consult. These are only
# used for external downloads; an already-installed Editor runs without DNS.
printf 'nameserver 1.1.1.1\nnameserver 8.8.8.8\n' > "$root/etc/resolv.conf"
mkdir -p "$root/etc/udhcpc"
printf 'RESOLV_CONF="no"\n' > "$root/etc/udhcpc/udhcpc.conf"
cat > "$root/etc/docker/daemon.json" <<'DOCKER'
{"log-driver":"local","log-opts":{"max-size":"10m","max-file":"3"}}
DOCKER
if ! grep -q 'ttyAMA0::respawn' "$root/etc/inittab"; then
  printf 'ttyAMA0::respawn:/sbin/getty -L 115200 ttyAMA0 vt100\n' >> "$root/etc/inittab"
fi

# Generate a unique password on the first boot and show it only on the local
# serial console. The distributed image contains no shared root credential.
cat > "$root/etc/init.d/cut-editor-firstboot" <<'FIRSTBOOT'
#!/sbin/openrc-run
description="Generate a private first-boot console password"
depend() { need localmount; before docker; }
start() {
  if [ ! -f /etc/cut-editor-firstboot.done ]; then
    password="$(openssl rand -hex 16)" || return 1
    printf 'root:%s\n' "$password" | chpasswd || return 1
    touch /etc/cut-editor-firstboot.done
    chmod 600 /etc/cut-editor-firstboot.done
    printf '\nCut Editor guest root password (shown once): %s\n' "$password" > /dev/ttyAMA0
  fi
}
FIRSTBOOT
chmod 755 "$root/etc/init.d/cut-editor-firstboot"
cat > "$root/etc/init.d/cut-editor-docker-check" <<'CHECK'
#!/sbin/openrc-run
description="Confirm Docker Engine and Compose in the guest"
depend() { need docker; after networking; }
start() {
  if docker info >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then
    printf 'CUT_EDITOR_DOCKER_READY\n' > /dev/ttyAMA0
  else
    printf 'CUT_EDITOR_DOCKER_FAILED\n' > /dev/ttyAMA0
    return 1
  fi
}
CHECK
chmod 755 "$root/etc/init.d/cut-editor-docker-check"
chroot "$root" rc-update add networking boot
chroot "$root" rc-update add cut-editor-firstboot boot
chroot "$root" rc-update add docker default
chroot "$root" rc-update add qemu-guest-agent default
chroot "$root" rc-update add cut-editor-docker-check default

kernel_version="$(ls "$root/lib/modules" | head -n 1)"
chroot "$root" mkinitfs -F 'base virtio ext4 scsi' -o /boot/initramfs-virt "$kernel_version"
cp "$root/boot/vmlinuz-virt" /out/vmlinuz-virt
cp "$root/boot/initramfs-virt" /out/initramfs-virt
truncate -s "${ROOTFS_GIB}G" /out/rootfs.img
mkfs.ext4 -F -q -O ^metadata_csum_seed,^orphan_file -d "$root" /out/rootfs.img
chown "$OUT_UID:$OUT_GID" /out/vmlinuz-virt /out/initramfs-virt /out/rootfs.img
chmod 644 /out/vmlinuz-virt /out/initramfs-virt
chmod 600 /out/rootfs.img
GUEST

gzip -1 -c "$out_dir/rootfs.img" > "$out_dir/rootfs.img.gz"
(cd "$out_dir" && sha256sum vmlinuz-virt initramfs-virt rootfs.img.gz > SHA256SUMS)
printf 'Guest assets ready in %s\n' "$out_dir"
