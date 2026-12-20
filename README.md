# CIP-Core Xfce Edition

CIP-Core Xfce Edition is a downstream desktop image for **x86-64 UEFI PCs**
built on Debian Trixie, Xfce, Isar, and the Linux CIP kernel. The image includes
desktop graphics and Wi-Fi profiles, first-boot enrollment, and recovery tools.

> [!NOTE]
> Trixie is the development baseline. The Linux 6.12-CIP image builds from
> the GitHub checkout. Hardware validation of that exact WIC is pending,
> and the Forky profile is experimental.

## Build the Trixie Xfce image

Use a Linux build environment with Git and Docker or Podman. The recommended
build uses Linux 6.12.120-cip37 with the broad GPU and Wi-Fi profiles.

> [!WARNING]
> The `--isar-privileged` build below gives build jobs root-level access on
> the host. Access to the system Docker socket, including through membership
> in the `docker` group, also grants root-level privileges. Run privileged
> builds only with trusted source and container images on a dedicated build
> host or disposable VM. Keep personal credentials and unrelated host
> directories out of the build environment.
> [Docker Engine security guidance](https://docs.docker.com/engine/security/) ·
> [Docker group privileges](https://docs.docker.com/engine/install/linux-postinstall/#manage-docker-as-a-non-root-user)

Prefer rootless Podman with `KAS_CONTAINER_ENGINE=podman ./kas-container --isar-rootless build`
with the same configuration files on a Linux host with kernel 6.7 or newer.
Rootless builds still share the build host's kernel. Use a disposable VM to
review untrusted changes.
[kas container build documentation](https://kas.readthedocs.io/en/latest/userguide/kas-container.html)

Read the runtime warning and type `PRIVILEGED` when prompted. For an approved
non-interactive build, put `--authorize-privileged` before the subcommand on
that invocation. The warning remains in the log. System Docker and custom
runtime arguments also require authorization.

```sh
git clone https://github.com/KyotoBlazeDev/CIP-Core-Xfce.git
cd CIP-Core-Xfce
./kas-container --isar-privileged build \
  kas-cip.yml:kas/board/x86-uefi.yml:kas-xfce-broad-gpu.yml:kas-xfce-broad-wifi.yml:kas-xfce-cip37.yml
```

To build the previous baseline with Linux 6.12.111-cip32, replace
`kas-xfce-cip37.yml` with `kas-xfce-cip32.yml` in the command above.

The build writes its artifacts to `build/tmp/deploy/images/x86-uefi/`.

| Artifact | Purpose |
| --- | --- |
| `.wic` | Bootable disk image for USB or VM testing |
| `.wic.spdx.json` | SPDX software bill of materials for the matching WIC |
| `.wic.manifest` | Package and version list for the matching WIC |

For Lenovo ThinkPad pilot builds and per-model qualification, see the
[pilot profile and acceptance checklist](doc/README.thinkpad-pilot.md).

### Build with a preferred desktop language

Isar keeps translation files for the locales listed in `LOCALE_GEN`. Generating
a locale after installation leaves the translation files that Isar filtered out
absent. Include the language at build time so Xfce and other Debian packages
can install their available translations.

Append `:kas-xfce-language.yml` to your Xfce build configuration. The overlay
uses Indonesian as an example and keeps English available.
The image filename includes the default locale, such as `id_ID.UTF-8`.

```sh
./kas-container --isar-privileged build \
  kas-cip.yml:kas/board/x86-uefi.yml:kas-xfce-broad-gpu.yml:kas-xfce-broad-wifi.yml:kas-xfce-cip37.yml:kas-xfce-language.yml
```

To choose a different language, use its UTF-8 entry from Debian's
`/etc/locale.gen` in `LOCALE_GEN` and set `LOCALE_DEFAULT` to that locale name.
For example, use `ja_JP.UTF-8 UTF-8` and `ja_JP.UTF-8` for Japanese. Keep
additional entries separated by literal `\n`. Each application uses the
translations provided by its Debian package. After signing in to Xfce, run
`locale` to check the session language and `locale -a` to see the generated locales.

### Add a desktop language after installation

You can add a language to an installed system using Debian APT and an
administrator account. The steps below use Indonesian. For another language,
use its UTF-8 locale from `/etc/locale.gen` and substitute the matching catalog
directories. For example, Japanese uses `ja_JP.UTF-8` and the directories
`ja` and `ja_JP`.

1. Allow dpkg to install the language's translation catalogs. The
   `90xfce-locales` file is read after Isar's `50isar-locales` filter.
   To add more languages later, edit `90xfce-locales` and keep the existing
   entries.

   ```sh
   sudoedit /etc/dpkg/dpkg.cfg.d/90xfce-locales
   ```

   Add these lines and save the file.

   ```text
   path-include=/usr/share/locale/id
   path-include=/usr/share/locale/id/*
   path-include=/usr/share/locale/id_ID
   path-include=/usr/share/locale/id_ID/*
   ```

2. Generate the locale and set the system default. At the first prompt,
   select `id_ID.UTF-8 UTF-8` and keep any locales you still use. In the
   second prompt, select `id_ID.UTF-8` as the default.

   ```sh
   sudo dpkg-reconfigure locales
   ```

3. Reinstall the desktop packages so dpkg restores their available
   translations. Some applications ship catalogs in a separate data
   package, such as `thunar-data` for Thunar.

   ```sh
   sudo apt update
   sudo apt install --reinstall xfce4-panel xfce4-session xfce4-settings \
     xfce4-appfinder xfdesktop4 xfdesktop4-data xfwm4 thunar thunar-data \
     libxfce4ui-common libxfce4util-common libgarcon-common libgtk-3-common \
     lightdm-gtk-greeter
   ```

4. Sign out and back in, then run `locale` in an Xfce terminal to check
   that `LANG` matches your chosen locale. If the login screen offers a
   language selector, choose your language there as well.

### Build and run the VirtualBox preset

```sh
./kas-container --isar-privileged build \
  kas-cip.yml:kas/board/x86-uefi.yml:kas-xfce-cip32.yml:kas-xfce-virtualbox.yml
```

Use the WIC with `virtualbox` in its name to create a VirtualBox disk image.
In the VM settings, enable EFI, select **VMSVGA** for graphics, and set
**Pointing Device** to **USB Tablet** for absolute mouse positioning.

```sh
VBoxManage convertfromraw /path/to/image-virtualbox.wic cip-core-xfce.vdi --format VDI
```

For automatic display resizing, complete first-user setup and enable Debian
Fast Track in the guest. The preset includes the archive keyring and the CIP
kernel's VirtualBox guest driver. Follow the repository setup for your release
in the [Trixie Fast Track instructions](https://fasttrack.debian.net/) or the
[Bookworm Fast Track instructions](https://fasttrack.debian.net/bookworm.html).
Install the guest utilities from that repository and reboot.

```sh
sudo apt update
sudo apt install virtualbox-guest-x11
sudo reboot
```

Sign in to Xfce, enable **View → Auto-resize Guest Display** in VirtualBox,
and resize the VM window. The desktop resolution should follow the window, and
the pointer should move across its boundary without pressing the Host key.

## Build validation

On December 13, 2026, the Trixie broad GPU and Wi-Fi images from
[2220d9b](https://github.com/KyotoBlazeDev/CIP-Core-Xfce/commit/2220d9be319aea3940bd44f84b54c32d77435e07)
passed the UEFI boot smoke test in QEMU with OVMF and VirtIO graphics.
Both 6.12.120-cip37 and 6.12.111-cip32 reached the LightDM login screen.
Only `linux-image-cip` differed between the two 1,014-package manifests.
Both guests logged the same MWAIT, VSOCK and ALSA rule errors before login.
Physical GPU and Wi-Fi validation remains pending for these images.

On November 23, 2026, all 127 BitBake tasks passed from GitHub source
commit [9344123](https://github.com/KyotoBlazeDev/CIP-Core-Xfce/commit/9344123bf5f96163b62a36d1572fa88de13248ce).
The build produced the Trixie x86-UEFI WIC and its matching SPDX 2.3 report.
The WIC manifest lists the kernel package version
`6.12.111-cip32+r0+yoga1+gpu1+wifi1`.

On December 10, 2026, the
[post-install language steps](#add-a-desktop-language-after-installation)
were tested on an existing Debian Trixie Xfce image in QEMU using cached
Debian packages. After signing out and back in, the Xfce session reported
`LANG=id_ID.UTF-8`, and the panel, desktop icons, and Thunar menus appeared
in Indonesian. The switch required neither an image rebuild nor a guest reboot.

## Boot and test

> [!WARNING]
> Flashing the WIC overwrites the selected drive. Verify the target by
> model and capacity before writing. To evaluate the desktop, boot a
> dedicated USB stick and leave the internal drive alone.

Boot in UEFI mode. Complete first-user setup at the console, then sign in
to Xfce. See the [Preflight and installer guide](recipes-support/cip-core-installer/README.md)
for enrollment and storage checks.
For a shared Windows SSD, see [Install alongside Windows on one SSD](recipes-support/cip-core-installer/README.md#install-alongside-windows-on-one-ssd).

The ThinkPad L15 Gen 2 AMD passed AMDGPU and Wi-Fi checks on the 6.1 build.
The Yoga Slim 7 Carbon passed touchpad and Iris Xe checks on the 6.12 test
kernel. These results apply to those builds. The RTX 5060 was detected over
PCI, but Nouveau on the tested 6.1 image could not initialize it. See the
[GPU kernel configuration](recipes-kernel/linux/files/xfce-broad-gpu.cfg) for enabled drivers.

For changes and bug reports, see [Contributing](CONTRIBUTING.md). The
[upstream Isar CIP-Core project](https://gitlab.com/cip-project/cip-core/isar-cip-core)
maintains the generic image layer.

## Security and vulnerability disclosure

- **CIP-Core Xfce changes.** Report suspected vulnerabilities privately using
  the fork's GitLab issue tracker. Select **Turn on confidentiality** before
  submitting. If that option is unavailable, keep the details private and ask
  a maintainer for a private reporting channel.
  [Open a confidential report](https://gitlab.com/KyotoBlazeDev/cip-core-xfce/-/issues/new)
- **Upstream Isar CIP-Core.** Email [security@cip-project.org](mailto:security@cip-project.org)
  and follow the guidance in the [upstream security policy](SECURITY.md).

Include the affected image or component, the release or commit SHA, the impact
and affected privileges, and enough detail for maintainers to verify the issue.
Remove credentials and personal data from logs and attachments. Test only on
systems you own or have permission to test. Keep vulnerability details out of
public issues, merge requests, and discussions while coordinating disclosure
with the maintainers.

## CIP Core Generic Profile demonstration and test images

This generates bootable images for virtual and physical targets using the
Debian package set of the [CIP](https://www.cip-project.org/) Core Generic
Profile and the CIP SLTS kernel.

The build system used for this is [Isar](https://github.com/ilbers/isar), an
image generator that assembles Debian binaries or builds individual packages
from scratch.

### Building Target Images

Install docker or podman. For true unprivileged builds, podman is recommended.
See [kas documentation](https://kas.readthedocs.io/en/latest/userguide/kas-container.html)
for more details.

Open up the image configuration menu and select the desired target and its
options:

    ./kas-container menu

You can directly start the build from the menu.

If you prefer selecting the configuration via the command line, this builds
the BeagleBone Black target image with real-time kernel, e.g.:

    ./kas-container build kas-cip.yml:kas/board/bbb.yml:kas/opt/rt.yml


### Running Target Images

When having built a virtual QEMU target image, this can be started directly.
Run, e.g.,

    ./start-qemu.sh x86

when having built a QEMU AMD64 image. Using the image configuration menu will
initialize variables used by start-qemu.sh with fitting defaults. Otherwise, a
security image for QEMU can be started like this:

    TARGET_IMAGE=cip-core-image-security ./start-qemu.sh x86

For using the Firmware TPM / UEFI key storage option with a virtual target
(`kas/opt/ftpm-stmm.yml`), QEMU v10.2.0 or newer is required.

Physical targets generate bootable images under `build/tmp/deploy/images/`.
Flashing a WIC or hybrid installer ISO overwrites the whole destination disk.
Back up the destination, unmount its partitions, and use `lsblk -o
NAME,TYPE,SIZE,MODEL,SERIAL,TRAN,MOUNTPOINTS` to identify it. Use its whole-disk
`/dev/disk/by-id/` link, without a partition suffix. The writer checks that the
destination is a USB or removable disk. Use a USB card reader if your SD
reader does not expose a stable disk ID.

```sh
sudo scripts/flash-image.py IMAGE.wic /dev/disk/by-id/DEVICE_ID
```

Check the displayed model, serial, and size, then type the exact `DEVICE_ID`.
Approved unattended jobs can pass `--confirm-device DEVICE_ID` explicitly.
The writer still checks the destination and requires exclusive access.

### Xfce boot smoke test

Boot the Xfce WIC image with UEFI in a virtual machine. Confirm that the login
screen appears, then copy `tests/xfce-boot-smoke.sh` into the guest and run
`sh xfce-boot-smoke.sh` from a guest terminal. It checks UEFI, the running CIP
kernel, the Xfce session and LightDM packages, and the active display manager.
Pass an expected `uname -r` value as the first argument to check an exact
kernel release.

### Documentation

The following topics are in separate READMEs:
 - [Secureboot](./doc/README.secureboot.md)
 - [Update process with SWUpdate](./doc/README.swupdate.md)
 - [Update and Secure boot signing](./doc/README.signing.md)
 - [Encryption with TPM2](./doc/README.tpm2.encryption.md)
 - [Factory-reset](./doc/README.factory-reset.md)
 - [Release policy](./doc/README_version-release-policy.md)

### Community Resources

Mailing list:

 - cip-dev@lists.cip-project.org

 - Subscription:
   - cip-dev+subscribe@lists.cip-project.org
   - https://lists.cip-project.org/g/cip-dev

 - Archives:
   - https://lore.kernel.org/cip-dev/
   - https://lists.cip-project.org/g/cip-dev

Continuous integration:

  - https://gitlab.com/cip-project/cip-core/isar-cip-core/-/pipelines

Please see [CONTRIBUTING.md](CONTRIBUTING.md) for the contribution process.


### Credits

- The Civil Infrastructure Platform (CIP) and the
  [ISAR CIP Core contributors](https://gitlab.com/cip-project/cip-core/isar-cip-core/-/graphs/master) maintain the upstream recipes and build configurations this project builds on.
- The [Isar contributors](https://github.com/ilbers/isar/graphs/contributors)
  develop the image build system.
- The [Debian](https://www.debian.org/) and
  [Xfce](https://www.xfce.org/) communities provide the package base and desktop
  environment.
- The [Linux kernel community](https://www.kernel.org/) and CIP kernel maintainers provide the kernel foundation, hardware support, security fixes, and long-term maintenance.
- [KyotoBlazeDev](https://github.com/KyotoBlazeDev) contributed the Xfce image
  recipes, hardware profiles, installer integration, and build documentation in
  this repository.

Thanks to all contributors and maintainers of isar-cip-core! Downstream contributions are welcome and greatly appreciated! For upstream, please report any bugs or merges through the official Civil Infrastructure Platform (CIP) mailing list and GitLab Work (Issues).

### Side Notes
The upstream layer is provided under the MIT license; check [COPYING](COPYING) for more information.

### License

Unless otherwise stated in the respective file, files in this layer are
provided under the MIT license; see the COPYING file. Patches (files ending with
.patch) are licensed according to their target project and file, typically
GPLv2.
