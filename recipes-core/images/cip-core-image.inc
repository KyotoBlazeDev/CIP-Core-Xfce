#
# CIP Core
#
# Copyright (c) Siemens AG, 2019-2024
#
# Authors:
#  Jan Kiszka <jan.kiszka@siemens.com>
#
# SPDX-License-Identifier: MIT
#

inherit image

IMAGE_INSTALL:append:factory-reset = " factory-reset-helper"

python do_rootfs_install:prepend:factory-reset() {
    if not d.getVar("IMAGE_INITRD"):
        bb.fatal("Factory reset requires an image initramfs that includes initramfs-factory-reset-hook.")
}

ISAR_RELEASE_CMD = "git -C ${LAYERDIR_cip-core} describe --tags --dirty --always --match 'v[0-9].[0-9]*'"
