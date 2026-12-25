#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail

if (( $# != 2 )); then
    echo "Usage: $0 CALAMARES-LIVE.wic OUTPUT.iso" >&2
    exit 2
fi

image=$(realpath -- "$1")
output=$(realpath -m -- "$2")
case "$image" in *-calamares-live*.wic) ;; *) echo "Expected a Calamares live WIC" >&2; exit 2 ;; esac
case "$output" in *.iso) ;; *) echo "Expected an .iso output filename" >&2; exit 2 ;; esac
[[ -f "$image" && ! -e "$output" ]]
for tool in sfdisk python3 losetup mount umount mksquashfs grub-mkrescue xorriso mformat; do
    command -v "$tool" >/dev/null || { echo "Missing tool: $tool" >&2; exit 1; }
done

printf '%s\n' 'WARNING: ISO assembly uses host loop-device and mount privileges. Use only a trusted WIC on a dedicated build host or disposable VM.' >&2

work=$(mktemp -d -- "$(dirname "$output")/.thinkpad-iso.XXXXXXXX")
loop=
cleanup() {
    if mountpoint -q "$work/root"; then
        umount "$work/root" || return
    fi
    if [[ -n "$loop" ]]; then losetup -d "$loop" || return; fi
    rm -rf -- "$work"
}
trap cleanup EXIT
mkdir -p "$work/root" "$work/iso/live" "$work/iso/boot/grub"

range=$(sfdisk --json -- "$image" | python3 -c '
import json, sys
table = json.load(sys.stdin)["partitiontable"]
(root,) = (part for part in table["partitions"] if part.get("name") == "platform")
print(root["start"] * table["sectorsize"], root["size"] * table["sectorsize"])
')
read -r offset limit <<< "$range"
loop=$(losetup --find --show --read-only --offset "$offset" --sizelimit "$limit" -- "$image")
mount -t ext4 -o ro,noload,nodev,nosuid,noexec -- "$loop" "$work/root"
[[ -f "$work/root/etc/calamares/settings.conf" && -f "$work/root/usr/bin/calamares" ]]
if [[ -e "$work/root/var/lib/cip-core/first-user-pending" ]] ||
   [[ ! -f "$work/root/usr/lib/live/config/0025-cip-live-account" ]]; then
    echo "The WIC does not have a clean Calamares live root filesystem." >&2
    exit 1
fi
kernels=("$work/root"/boot/vmlinuz-*)
[[ ${#kernels[@]} -eq 1 && -f "${kernels[0]}" ]]
release=${kernels[0]##*/vmlinuz-}
install -m 0644 "${kernels[0]}" "$work/iso/live/vmlinuz"
install -m 0644 "$work/root/boot/initrd.img-$release" "$work/iso/live/initrd.img"

# The WIC's fstab contains disk-specific UUIDs. Calamares writes a fresh
# fstab for the destination. CIP37 enables the gzip SquashFS decoder.
mksquashfs "$work/root" "$work/iso/live/filesystem.squashfs" -noappend -comp gzip \
    -processors "${ISO_SQUASHFS_JOBS:-4}" -e etc/fstab

cat > "$work/iso/boot/grub/grub.cfg" <<'GRUB'
set default=0
set timeout=5
serial --unit=0 --speed=115200
terminal_input --append serial
terminal_output --append serial

menuentry 'Try or install CIP-Core Xfce' {
    linux /live/vmlinuz boot=live components username=cip-live hostname=cip-live console=ttyS0,115200 console=tty0
    initrd /live/initrd.img
}
GRUB

grub-mkrescue -d /usr/lib/grub/x86_64-efi -o "$work/pilot.iso" "$work/iso" -- -volid CIP_XFCE_PILOT
mv -n -- "$work/pilot.iso" "$output"
test ! -e "$work/pilot.iso"
