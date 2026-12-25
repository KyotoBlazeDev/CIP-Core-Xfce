# Lenovo ThinkPad pilot

Build the Trixie CIP38 image for x86-64 UEFI ThinkPads with Intel or AMD
processors from the repository root.

```sh
./kas-container --isar-privileged build kas-xfce-thinkpad.yml
```

Use this raw pilot WIC from `build/tmp/deploy/images/x86-uefi/`.

```text
cip-core-image-xfce-cip-core-trixie-x86-uefi-thinkpad-pilot-cip38-broad-gpu-broad-wifi.wic
```

Keep the matching WIC manifest, bmap, SPDX and CycloneDX files, and record
the layer and Isar revisions and WIC SHA-256 in the pilot handoff.

The WIC overwrites the entire target disk. Use the
[confirmed removable-media writer](../README.md#running-target-images) for
the WIC or hybrid installer ISO. Boot from a dedicated USB drive first and
use a spare SSD for internal installation. Verify the exact image
size and the target's 512-byte logical-sector layout. The stock layout uses
unencrypted ext4 and leaves the rest of a larger SSD unallocated. Validate
GPT relocation and root expansion before measuring space after updates.

This pilot uses unsigned GRUB and kernel binaries. Use a pilot unit whose
approved firmware configuration permits booting them. A Secure Boot deployment
requires a separately signed image and validation under the fleet trust policy.

Record the exact Lenovo machine type, UEFI version and Wi-Fi adapter. Check
UEFI USB and internal NVMe boot, AMDGPU acceleration, display and brightness,
Wi-Fi, Bluetooth, suspend/resume, audio, keyboard, touchpad and TrackPoint.
Verify that first-user setup creates the recipient's administrator account.
Leave enrollment pending on units handed to recipients, and confirm that
machine IDs differ between units after first boot.

## Calamares installer ISO

Build the installer variant and pack its live WIC. The ISO packer needs Linux
loop-device and mount privileges, Python 3, fdisk, squashfs-tools, xorriso,
mtools, and the amd64 EFI GRUB modules.

```sh
./kas-container --isar-privileged build kas-xfce-thinkpad-iso.yml
deploy=build/tmp/deploy/images/x86-uefi
pilot=cip-core-image-xfce-cip-core-trixie-x86-uefi-thinkpad-pilot-cip38-broad-gpu-broad-wifi
sudo scripts/build-thinkpad-iso.sh \
  "$deploy/$pilot-calamares-live.wic" \
  "$deploy/cip-core-xfce-thinkpad-pilot-amd64.iso"
```

Boot the ISO in x86-64 UEFI mode under a firmware policy that permits the
pilot’s unsigned boot chain. Open **Install CIP-Core Xfce** from the live
desktop’s System menu. Calamares creates the installed administrator account
and writes a new partition layout and bootloader if you select **Erase disk**.
Review the selected disk and the complete operation list on the Summary
page. Accept the final Calamares confirmation only after verifying the disk.
After installation, the firmware entry is **CIP-Core_Xfce** and the GRUB
menu uses **CIP-Core Xfce GNU/Linux**.
For QEMU testing, use UEFI firmware, virtio graphics (`-vga virtio`), and a
blank NVMe disk of at least 24 GiB. Remove the ISO before booting the installed
system.

## Model qualification

Use Lenovo's exact machine type and component IDs when assigning pilot units.
A pass applies to the tested hardware configuration, firmware settings and
image checksum. Keep the L15 Gen 2 AMD in the pilot as a regression unit.
Include the newest Intel and AMD models in the intended fleet, plus any
optional GPU or Wi-Fi configurations and workstation or dock combinations.

| Hardware group | Checks to add to the baseline |
| --- | --- |
| Recent Intel and AMD platforms | Graphics acceleration and external displays, current Wi-Fi adapter support, microphone and speakers, and repeated suspend/resume on battery and AC |
| Mobile workstations and docked units | Integrated and discrete GPU operation, each required dock display output, USB-C charging, USB devices and Ethernet after hot plug and resume |
| Optional devices | Camera, fingerprint reader, WWAN and other devices required by the deployment |
| Legacy BIOS and 32-bit models | Use a separate boot and architecture profile. The pilot requires 64-bit UEFI. |
| ARM64 models | Evaluate a separate board-specific image, firmware and kernel. The x86-64 WIC cannot boot on these units. See [Lenovo's Snapdragon ThinkPad T14s Gen 6 specifications](https://psref.lenovo.com/product/ThinkPad/ThinkPad_T14s_Gen_6_Snapdragon). |

The CIP38 pilot includes Intel i915 and Xe, AMDGPU, and Intel iwlwifi.
It also builds MediaTek MT7925 PCIe and USB, Qualcomm ath12k, and Realtek
RTL8922AE Wi-Fi modules. The image includes Debian's matching vendor firmware
packages. The kernel's normal device matching selects the graphics driver.
Devices that require a newer kernel or firmware still need a separate
qualification build.

Record pass, fail, or untested for each required check. If a device fails,
record the PCI/USB ID, kernel version and relevant boot messages before
qualifying a different kernel or firmware package. A UEFI VM pass verifies
the image's boot path. Add a physical result before claiming model support.

The existing `kas-xfce-thinkpad-l15-gen2-amd.yml` entry point remains
available for the previous artifact name and inherits the same profile.

## Before redistribution

- Reconcile the WIC manifest against exact source package names and versions in
  `build/downloads/deb-src/` and `build/tmp/deploy/isar-source/`. Include
  the sources for the generated EFI payload and verify the files referenced by
  each source descriptor. Keep the pinned build inputs and local patches.
  The source cache is a build input for compliance review and may contain
  packages from other builds. Check for missing versions and verify payload
  checksums for the variant you intend to distribute. If distributing both
  variants, run the check once per manifest.

  ```sh
  deploy=build/tmp/deploy/images/x86-uefi
  pilot=cip-core-image-xfce-cip-core-trixie-x86-uefi-thinkpad-pilot-cip38-broad-gpu-broad-wifi
  manifest="$deploy/$pilot.wic.manifest"
  # For the Calamares ISO, use "$deploy/$pilot-calamares-live.wic.manifest".
  python3 scripts/check-wic-sources.py \
    "$manifest" \
    build/downloads/deb-src build/tmp/deploy/isar-source
  ```
- Review the firmware and CPU microcode terms for the exact files shipped.
  Preserve applicable notices and prepare the corresponding-source delivery
  and any required installation information for recipients.
- Review the ThinkPad-specific CI security report and the CIP kernel
  advisories. Record how deployed systems will receive CIP kernel updates and
  verify the upgrade and reboot on a pilot unit.
- Repeat acceptance tests for the exact image checksum selected for release.
