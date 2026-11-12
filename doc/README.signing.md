# Handling of signing processes in isar-cip-core

This document describes how to replace the signing scripts
in isar-cip-core.

In isar-cip-core provides the infrastructure to sign:
 - EFI binaries
   - efibootguard binary
   - unified kernel image
 - update binary for SWUpdate

isar-cip-core uses the Debian snake-oil keys as to provide an example and during
testing.


## Signing an update binary(*.swu)

A swu contains the signature of the `sw-description` file with the name `sw-description.sig`.
This `sw-description.sig` file is created during the swu image build process by calling
a script called `/usr/bin/sign-swu`. The script is called by class `classes-recipe/swupdate.bbclass`.
The script has the following call signature:

`sign-swu <unsigned file name> <signature file name>`

The default implementation of isar-cip-core is `recipes-devtools/swupdate-signer/swupdate-signer-cms_0.1.bb`.

To validate a signed *.swu the image needs to contain the public part of the certificate which
is stored in the recipe `recipes-devtools/swupdate-certificates/swupdate-certificates_0.2.bb`

### Out-of-tree signing

Sometimes an update cannot be signed during the build, for example because
access to the signing infrastructure is restricted, or because signing requires
a second factor that cannot easily be integrated into the build environment.
In that case, build the `.swu` image as usual and sign it afterwards with
`scripts/sign-swu.sh`.

This should remain the exception; prefer signing during the build where
possible (see [Replace signing scripts](#replace-signing-scripts)). The script
is also handy for trying out different signers, keys or signature modifications
without changing the build environment.

#### Usage

```
scripts/sign-swu.sh [OPTIONS] SWU_FILE [-- SIGNER_SCRIPT [SIGNER_ARGS...]]
```

The script

1. extracts `SWU_FILE` into a temporary directory,
2. calls the signer to create a new `sw-description.sig` for `sw-description`
   (an existing signature is replaced), and
3. repacks the image to `<name>.signed.swu` next to `SWU_FILE`, or to the file
   given with `-o`/`--output`. The original image is not modified.

Everything after `--` is the signer command line. If it is omitted,
`recipes-devtools/swupdate-signer/files/sign-swu-cms` is used with the Debian
snake-oil key and certificate from this repository. This is suitable for
testing only.

`SIGNER_SCRIPT` is any script that can be invoked like:

```
SIGNER_SCRIPT [SIGNER_ARGS...] SIGNEE SIGNED
```

where `SIGNEE` and `SIGNED` are provided by `sign-swu.sh` automatically.

#### Example
```
scripts/sign-swu.sh -o signed-update.swu <image>.swu -- \
    recipes-devtools/swupdate-signer/files/sign-swu-cms -k project.key -c project-ca.pem
```


## Signing an EFI binary

EFI binaries are signed with the script `/usr/bin/sign_secure_image.sh`.
The script is called by the wic plugins scripts/lib/wic/plugins/source/efibootguard-boot.py
and scripts/lib/wic/plugins/source/efibootguard-efi.py. The script has the following
call signature:

```
sign_secure_image <unsigned efi binary> <signed efi binary>
```

The default implementation of isar-cip-core is `recipes-devtools/ebg-secure-boot-signer/ebg-secure-boot-signer_0.2.bb`.
The certificates used by that script are provided by the package
`recipes-devtools/secure-boot-secrets/secure-boot-snakeoil_0.2.bb`.

# Replace signing scripts

The preferred way to add your own signer is to use
the overload the necessary recipes with `PREFERRED_PROVIDER`.

## SWUpdate update binaries (*.swu)

To use a project specific signing script, e.g. when using a HSM,
add the following lines to the build configuration (kas file or in the
conf directory).

`PREFERRED_PROVIDER_swupdate-signer = "<swu signing package>"`

The project specific public certificate can be replaced by
setting:
`PREFERRED_PROVIDER_swupdate-certificates = "<swu certificate>"`

### Content of the swu signing package

The swu signing package needs to provide an script at the
location `/usr/bin/sign-swu` with the call signature:

`sign-swu <unsigned file name> <signature file name>`

The package can provide additional files necessary for the signing process
or a separate package can be used.

## EFI binaries

To use a project specific own signing script, e.g. by using an HSM,
add the following lines to the build configuration (kas file or in the
`conf` directory).

`PREFERRED_PROVIDER_ebg-secure-boot-signer = "<efi signing package>"`

Alternatively an own file name can be used by modifying the signwith parameter
of the boot partitions and bootloader partition as described in [README.secureboot.md](./doc/README.secureboot.md#wic)

### Content of the efi signing package

The efi signing package needs to provide an script at the
location `/usr/bin/sign_secure_image.sh` with the call signature:

`sign_secure_image <unsigned efi binary> <signed efi binary>`

The package can provide additional files necessary for the signing process
or a separate package can be used.
