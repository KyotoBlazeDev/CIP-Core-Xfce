#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

suite=${1:?Debian suite required}
inventory=${2:?inventory directory required}
report=${3:?report directory required}

mkdir -p "$report"
result=0
{
    printf 'Debian suite: %s\n' "$suite"
    printf 'Layer revision: %s\n' "${CI_COMMIT_SHA:-unknown}"
    for package in fwupd fwupd-amd64-signed; do
        if awk -F '|' -v package="$package" '$3 == package ":amd64" { found = 1 } END { exit !found }' "$inventory/manifest"; then
            printf '%s: installed\n' "$package"
        else
            printf '%s: missing\n' "$package"
            result=1
        fi
    done

    printf '\nInstalled CIP kernel packages and source versions:\n'
    awk -F '|' '$1 ~ /^linux-cip($|-)/ && $3 ~ /^linux-image-/ { print $3, $4, "(source:", $1, $2 ")" }' "$inventory/manifest"
    printf '\nCVE-2026-40680: unverified for the CIP kernel.\n'
    printf 'AMD identifies the Linux AMDGPU issue in AMD-SB-4028. Verify the fixing change against the selected CIP source and downstream patches.\n'
    printf 'https://www.amd.com/en/resources/product-security/bulletin/amd-sb-4028.html\n'
} > "$report/image-checks.txt"
cat "$report/image-checks.txt"

cve_checker.py --suite "$suite" --status "$inventory/dpkg_status" \
    --output "$report/debian-cves.csv" || result=1
exit "$result"
