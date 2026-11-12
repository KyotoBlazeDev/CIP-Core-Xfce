#!/bin/sh
#
# Copyright (c) Siemens AG, 2026
#
# Authors:
#  Alexander Heinisch <alexander.heinisch@siemens.com>
#
# SPDX-License-Identifier: MIT
#

set -eu

script_dir=$(dirname "$(readlink -f "$0")")
default_signer_script="${script_dir}/../recipes-devtools/swupdate-signer/files/sign-swu-cms"
default_signer_key="${script_dir}/../recipes-devtools/swupdate-certificates/files/trixie/PkKek-1-snakeoil.key"
default_signer_cert="${script_dir}/../recipes-devtools/swupdate-certificates/files/trixie/PkKek-1-snakeoil.pem"

usage() {
	cat <<EOF
Usage: ${0##*/} [OPTIONS] SWU_FILE [-- SIGNER_SCRIPT [SIGNER_ARGS...]]

Sign the sw-description of an SWU image and repack it.

Arguments:
  SWU_FILE                SWU image to sign.
  SIGNER_SCRIPT           Signer script to use. It is invoked as
                            SIGNER_SCRIPT [SIGNER_ARGS...] SIGNEE SIGNED
                          and has to write the signature of SIGNEE to SIGNED.
                          Defaults to: "${default_signer_script}"
  SIGNER_ARGS             Additional arguments passed to SIGNER_SCRIPT.
                          Defaults to:
                            -k ${default_signer_key}
                            -c ${default_signer_cert}

Options:
  -o, --output FILE       Write the signed image to FILE. Defaults to SWU_FILE
                          with .swu replaced by .signed.swu.
  -h, --help              Show this help and exit.
EOF
}

bail_out() {
	echo "error: $1" >&2
	usage >&2
	exit 1
}

swu_file=""
output_file=""

while [ $# -gt 0 ]; do
	case "$1" in
	-h | --help)
		usage
		exit 0
		;;
	-o | --output)
		[ $# -ge 2 ] || bail_out "$1 requires an argument"
		output_file="$2"
		shift 2
		;;
	--)
		# The remaining arguments form the signer command.
		shift
		break
		;;
	-*)
		bail_out "unknown option: $1"
		;;
	*)
		[ -z "${swu_file}" ] || bail_out "only one SWU_FILE may be given"
		swu_file="$1"
		shift
		;;
	esac
done

if [ -z "${swu_file}" ]; then
	bail_out "no SWU file given"
fi

if [ ! -f "${swu_file}" ]; then
	bail_out "SWU file not found: ${swu_file}"
fi

swu_file=$(readlink -f "${swu_file}")
output_file=$(readlink -m "${output_file:-${swu_file%.swu}.signed.swu}")

if [ $# -eq 0 ]; then
	set -- "${default_signer_script}" \
		-k "${default_signer_key}" \
		-c "${default_signer_cert}"
fi

# Here the actual work starts
# 1. extract the $swu_file
# 2. sign it and
# 3. repack it to $output_file

workdir=$(mktemp -d)
trap 'rm -rf "${workdir}"' EXIT

extracted="${workdir}/extracted"
mkdir "${extracted}"
(cd "${extracted}" && cpio --extract --quiet --no-absolute-filenames <"${swu_file}")

if [ ! -f "${extracted}/sw-description" ]; then
	bail_out "no sw-description found in SWU image"
fi

"$@" "${extracted}/sw-description" "${extracted}/sw-description.sig"

if [ ! -s "${extracted}/sw-description.sig" ]; then
	bail_out "signer did not produce a signature"
fi

# Keep the order of the remaining files from the original image. The listing is
# written to a file first because "set -o pipefail" is not available in POSIX
# shells, so a failing cpio would go unnoticed inside a pipeline.
cpio --list --quiet <"${swu_file}" >"${workdir}/filelist"

# Only replace the output file once the image is complete.
(
	cd "${extracted}"
	{
		echo sw-description
		echo sw-description.sig
		grep -vx -e sw-description -e sw-description.sig "${workdir}/filelist"
	} | cpio --quiet --owner 0:0 --dereference --create --reproducible --format=crc
) >"${workdir}/signed.swu"
mv -f "${workdir}/signed.swu" "${output_file}"
echo "signed image written to ${output_file}"
