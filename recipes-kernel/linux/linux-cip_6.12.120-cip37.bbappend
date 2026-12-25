# SPDX-License-Identifier: MIT
require xfce-6.12.inc

SRC_URI:append:cip-xfce = " file://xfce-nft-fib-inet.cfg"
PR:append:cip-xfce = "+nftfib1"
