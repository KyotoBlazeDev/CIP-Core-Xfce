# SPDX-License-Identifier: MIT
MAINTAINER:cip-xfce = "${CIP_XFCE_MAINTAINER}"

CIP_XFCE_INTEL_WIFI ?= "0"
SRC_URI:append:cip-xfce = "${@bb.utils.contains('CIP_XFCE_INTEL_WIFI', '1', ' file://xfce-intel-wifi.cfg', '', d)}"

CIP_XFCE_I2C_TOUCHPAD ?= "0"
SRC_URI:append:cip-xfce = "${@bb.utils.contains('CIP_XFCE_I2C_TOUCHPAD', '1', ' file://xfce-i2c-touchpad.cfg', '', d)}"

CIP_XFCE_VIRTUALBOX ?= "0"
SRC_URI:append:cip-xfce = "${@bb.utils.contains('CIP_XFCE_VIRTUALBOX', '1', ' file://xfce-virtualbox.cfg', '', d)}"
PR:append:cip-xfce = "${@bb.utils.contains('CIP_XFCE_VIRTUALBOX', '1', '+vbox1', '', d)}"

CIP_XFCE_INTEL_AUDIO ?= "0"
SRC_URI:append:cip-xfce = "${@bb.utils.contains('CIP_XFCE_INTEL_AUDIO', '1', ' file://xfce-intel-audio.cfg', '', d)}"

CIP_XFCE_REMOVABLE_STORAGE ?= "0"
SRC_URI:append:cip-xfce = "${@bb.utils.contains('CIP_XFCE_REMOVABLE_STORAGE', '1', ' file://xfce-removable-storage.cfg', '', d)}"

# Give the Yoga build a newer Debian revision than the original lab package.
PR:append:cip-xfce = "${@bb.utils.contains('CIP_XFCE_I2C_TOUCHPAD', '1', '+yoga1', '', d)}"

CIP_XFCE_BROAD_GPU ?= "0"
SRC_URI:append:cip-xfce = "${@bb.utils.contains('CIP_XFCE_BROAD_GPU', '1', ' file://xfce-broad-gpu.cfg', '', d)}"
PR:append:cip-xfce = "${@bb.utils.contains('CIP_XFCE_BROAD_GPU', '1', '+gpu1', '', d)}"

CIP_XFCE_BROAD_WIFI ?= "0"
SRC_URI:append:cip-xfce = "${@bb.utils.contains('CIP_XFCE_BROAD_WIFI', '1', ' file://xfce-broad-wifi.cfg', '', d)}"
PR:append:cip-xfce = "${@bb.utils.contains('CIP_XFCE_BROAD_WIFI', '1', '+wifi1', '', d)}"

SRC_URI:append:cip-xfce = " file://xfce-btf.cfg"
PR:append:cip-xfce = "+btf1"

SRC_URI:append:cip-xfce = " file://xfce-zram.cfg"
PR:append:cip-xfce = "+zram1"

CIP_XFCE_THINKPAD_NEW_HARDWARE ?= "0"
SRC_URI:append:cip-xfce = "${@bb.utils.contains('CIP_XFCE_THINKPAD_NEW_HARDWARE', '1', ' file://xfce-thinkpad-new-hardware.cfg', '', d)}"
PR:append:cip-xfce = "${@bb.utils.contains('CIP_XFCE_THINKPAD_NEW_HARDWARE', '1', '+thinkpad1', '', d)}"
