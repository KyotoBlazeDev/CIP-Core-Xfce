# SPDX-License-Identifier: MIT
# Isar restores the cached rootfs over the existing tree. Keep the live
# installer separate from the desktop variant so stale files cannot carry over.
WORKDIR:append = "-calamares"
STAMP:append = "-calamares"
IMAGE_FULLNAME:append = "-calamares-live"
# Calamares links libpwquality; Isar does not install its recommended dictionary.
IMAGE_PREINSTALL += "cracklib-runtime wamerican"
# Format the EFI System Partition and unpack the SquashFS installation source.
IMAGE_PREINSTALL += "dosfstools squashfs-tools"
IMAGE_PREINSTALL += "calamares-settings-debian live-boot live-boot-initramfs-tools live-config live-config-systemd user-setup grub-efi-amd64-bin grub2-common efibootmgr qml6-module-qtquick qml6-module-qtquick-window"
ROOTFS_POSTPROCESS_COMMAND:append = " cip_xfce_configure_calamares"

CIP_CALAMARES_FILES = "${LAYERDIR_cip-core}/recipes-core/images/files/calamares"
do_rootfs_install[file-checksums] += " \
    ${CIP_CALAMARES_FILES}/0025-cip-live-account:True \
    ${CIP_CALAMARES_FILES}/settings.conf:True \
    ${CIP_CALAMARES_FILES}/packages.conf:True \
    ${CIP_CALAMARES_FILES}/install-cip-core:True \
    ${CIP_CALAMARES_FILES}/install-cip-core.desktop:True \
"

cip_xfce_configure_calamares() {
    # The live session and Calamares each create their own user.
    run_in_chroot "${ROOTFSDIR}" /usr/sbin/userdel --remove cipuser || return 1
    run_privileged install -m 0755 "${CIP_CALAMARES_FILES}/0025-cip-live-account" "${ROOTFSDIR}/usr/lib/live/config/0025-cip-live-account"
    # Calamares uses this name for both the GRUB distributor and the EFI entry.
    run_privileged sed -i 's/^\([[:space:]]*bootloaderEntryName:[[:space:]]*\).*/\1"CIP-Core Xfce"/' \
        "${ROOTFSDIR}/etc/calamares/branding/debian/branding.desc" || return 1
    run_privileged install -m 0644 "${CIP_CALAMARES_FILES}/settings.conf" "${ROOTFSDIR}/etc/calamares/settings.conf"
    run_privileged install -m 0644 "${CIP_CALAMARES_FILES}/packages.conf" "${ROOTFSDIR}/etc/calamares/modules/packages.conf"
    run_privileged install -m 0755 "${CIP_CALAMARES_FILES}/install-cip-core" "${ROOTFSDIR}/usr/bin/install-cip-core"
    run_privileged install -m 0644 "${CIP_CALAMARES_FILES}/install-cip-core.desktop" "${ROOTFSDIR}/usr/share/applications/install-cip-core.desktop"
    run_privileged rm -f "${ROOTFSDIR}/var/lib/cip-core/first-user-pending" \
        "${ROOTFSDIR}/etc/xdg/autostart/calamares-desktop-icon.desktop" \
        "${ROOTFSDIR}/usr/share/applications/calamares-install-debian.desktop"
}
