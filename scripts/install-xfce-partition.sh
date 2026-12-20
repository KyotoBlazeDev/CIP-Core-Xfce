#!/bin/bash
# SPDX-License-Identifier: MIT
# Install a stock Trixie Xfce root from an existing WIC onto a prepared partition.
set -euo pipefail
export LC_ALL=C

die() {
    printf '%s\n' "$*" >&2
    exit 1
}

if [[ ${1:-} == --help && $# == 1 ]]; then
    printf '%s\n' 'Usage: sudo install-xfce-partition.sh IMAGE.wic LINUX_PARTITION WINDOWS_ESP [--confirm-partuuid PARTUUID]'
    exit 0
fi
authorized_partuuid=
if [[ $# == 5 && $4 == --confirm-partuuid && -n $5 ]]; then
    authorized_partuuid=$5
    set -- "$1" "$2" "$3"
fi
[[ $# == 3 ]] || die "See --help for usage."
[[ $EUID == 0 && $(uname -m) == x86_64 ]] || die "Run as root on x86-64."
[[ -d /sys/firmware/efi/efivars ]] || die "UEFI variable access is required."
secure_boot=/sys/firmware/efi/efivars/SecureBoot-8be4df61-93ca-11d2-aa0d-00e098032b8c
[[ $(od -An -tu1 -j4 -N1 "$secure_boot" | tr -d '[:space:]') == 0 ]] ||
    die "This installer requires verified disabled Secure Boot."

for tool in lsblk wipefs blkid losetup mkfs.ext4 e2fsck grub-mkstandalone efibootmgr flock tar udevadm sfdisk; do
    command -v "$tool" >/dev/null || die "Missing command: $tool"
done
[[ -r /usr/lib/grub/x86_64-efi/modinfo.sh ]] || die "Install grub-efi-amd64-bin."
efibootmgr >/dev/null || die "Cannot read UEFI boot entries."
exec 9>/run/lock/cip-core-partition-install.lock
flock -n 9 || die "Another CIP-Core installation is active."

image=$(realpath -e -- "$1")
target=$(realpath -e -- "$2")
esp=$(realpath -e -- "$3")
[[ -f $image && $image == *.wic ]] || die "Provide an existing, uncompressed .wic file."
[[ -b $target && -b $esp && $target != "$esp" ]] || die "Specify two distinct block partitions."

field() {
    lsblk -dnro "$1" -- "$2"
}

check_idle() {
    local device=$1 name mounts holders
    name=${device##*/}
    mounts=$(field MOUNTPOINTS "$device")
    holders=$(ls -A -- "/sys/class/block/$name/holders")
    [[ -z $mounts && -z $holders ]] ||
        die "Partition is mounted, used as swap, or held by another device: $device"
    if awk -v device="$device" '$1 == device { active = 1 } END { exit !active }' /proc/swaps; then
        die "Partition is active swap: $device"
    fi
    [[ $(field RO "$device") == 0 ]] || die "Read-only partition: $device"
}

disk_name=$(field PKNAME "$target")
[[ -n $disk_name && $(field PKNAME "$esp") == "$disk_name" ]] ||
    die "The target and Windows EFI partition must be on the same disk."
disk=/dev/$disk_name
target_id=$(field PARTUUID "$target")
esp_id=$(field PARTUUID "$esp")
esp_number=$(<"/sys/class/block/${esp##*/}/partition")

check_destination() {
    local signatures
    sfdisk --verify "$disk" >/dev/null || die "The destination partition table failed verification."
    [[ $(field PTTYPE "$disk") == gpt &&
        $(field PKNAME "$target") == "$disk_name" && $(field PKNAME "$esp") == "$disk_name" &&
        $(field PARTUUID "$target") == "$target_id" && -n $target_id &&
        $(field PARTUUID "$esp") == "$esp_id" && -n $esp_id &&
        $(field PARTTYPE "$target") == 0fc63daf-8483-4772-8e79-3d69d8477de4 &&
        $(field PARTTYPE "$esp") == c12a7328-f81f-11d2-ba4b-00a0c93ec93b ]] ||
        die "Expected a GPT Linux filesystem partition and EFI System Partition."
    check_idle "$target"
    check_idle "$esp"
    signatures=$(wipefs --noheadings --output TYPE -- "$target") || die "Cannot inspect target signatures."
    [[ -z $signatures ]] ||
        die "Linux target already has a filesystem or other signature."
    [[ $(blkid -p -s TYPE -o value "$esp") == vfat ]] || die "Expected a FAT EFI partition."
}

check_destination
work=$(mktemp -d)
loop=
cleanup() {
    local status=$? dir
    trap - EXIT
    for dir in esp target source; do
        if mountpoint -q "$work/$dir"; then
            umount "$work/$dir" || status=1
        fi
    done
    if [[ -n $loop ]]; then
        losetup -d "$loop" || status=1
    fi
    rmdir "$work"/{esp,target,source} "$work" || status=1
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
mkdir "$work"/{esp,target,source}

loop=$(losetup --find --show --read-only --partscan -- "$image")
udevadm settle
source_partition=${loop}p2
[[ -b $source_partition &&
    $(blkid -p -s UUID -o value "$source_partition") == 1f55d66a-40d8-11ee-be56-0242ac120002 &&
    $(blkid -p -s TYPE -o value "$source_partition") == ext4 ]] ||
    die "Expected the stock Trixie Xfce WIC root partition."
e2fsck -fn "$source_partition" || die "The source filesystem failed its read-only check."
mount -t ext4 -o ro,noload,nodev,nosuid,noexec "$source_partition" "$work/source"
[[ -e $work/source/var/lib/dpkg/status &&
    -L $work/source/vmlinuz && -L $work/source/initrd.img &&
    -e $work/source/vmlinuz && -e $work/source/initrd.img ]] ||
    die "The source must contain the kernel and initramfs symlinks."

# Fit the source filesystem with extra room for ext4 metadata.
source_bytes=$(lsblk -bdnro SIZE "$source_partition")
target_bytes=$(lsblk -bdnro SIZE "$target")
(( target_bytes >= source_bytes + 268435456 )) ||
    die "The Linux partition must exceed the source root partition by at least 256 MiB."

check_windows_esp() {
    [[ -f $work/esp/EFI/Microsoft/Boot/bootmgfw.efi &&
        ! -e $work/esp/EFI/CIP-Core-Xfce ]] ||
        die "Expected Windows Boot Manager and an unused EFI/CIP-Core-Xfce directory."
}
mount -t vfat -o ro,nodev,nosuid,noexec "$esp" "$work/esp"
check_windows_esp
umount "$work/esp"

printf 'WARNING: Formatting will destroy data on %s (%s).\nImage: %s\nWindows EFI partition to update: %s (%s)\n' \
    "$target" "$target_id" "$image" "$esp" "$esp_id" >&2
printf 'A CIP-Core firmware boot entry will be added and may become the default.\n' >&2
if [[ -z $authorized_partuuid ]]; then
    [[ -t 0 && -z ${CI:-} ]] || die "Non-interactive installation requires --confirm-partuuid PARTUUID."
    printf 'Type the Linux partition PARTUUID to install: ' >&2
    read -r authorized_partuuid </dev/tty || die "Installation cancelled."
fi
[[ $authorized_partuuid == "$target_id" ]] || die "Installation cancelled: PARTUUID did not match."
check_destination

root_uuid=$(cat /proc/sys/kernel/random/uuid)
cat > "$work/grub.cfg" <<GRUB
set timeout=5
menuentry 'CIP-Core Xfce' {
    search --no-floppy --fs-uuid --set=root $root_uuid
    linux /vmlinuz root=UUID=$root_uuid ro rootwait
    initrd /initrd.img
}
GRUB
grub-mkstandalone -O x86_64-efi -o "$work/cip-core.efi" \
    "boot/grub/grub.cfg=$work/grub.cfg"

mount -t vfat -o rw,nodev,nosuid,noexec "$esp" "$work/esp"
check_windows_esp
esp_available=$(df -B1 --output=avail "$work/esp" | tail -n1)
(( esp_available >= $(stat -c %s "$work/cip-core.efi") + 1048576 )) ||
    die "Insufficient free space on the EFI System Partition."
check_idle "$target"
mkfs.ext4 -L CIP-XFCE -U "$root_uuid" "$target"
mount -t ext4 "$target" "$work/target"
tar -C "$work/source" --numeric-owner --acls --xattrs --xattrs-include='*' --sparse -cpf - . |
    tar -C "$work/target" --numeric-owner --acls --xattrs --xattrs-include='*' -xpf -
printf 'UUID=%s / ext4 defaults 0 1\n' "$root_uuid" > "$work/target/etc/fstab"
umount "$work/target"

mkdir "$work/esp/EFI/CIP-Core-Xfce"
install -m 0644 "$work/cip-core.efi" "$work/esp/EFI/CIP-Core-Xfce/grubx64.tmp"
mv -T "$work/esp/EFI/CIP-Core-Xfce/grubx64.tmp" "$work/esp/EFI/CIP-Core-Xfce/grubx64.efi"
umount "$work/esp"
efibootmgr --create --disk "$disk" --part "$esp_number" \
    --label 'CIP-Core Xfce' --loader '\EFI\CIP-Core-Xfce\grubx64.efi'
printf 'Installation complete. Select CIP-Core Xfce or Windows Boot Manager in the UEFI boot menu.\n'
