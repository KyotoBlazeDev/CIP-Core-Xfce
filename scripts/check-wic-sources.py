#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check that each source/version in an Isar WIC manifest has a complete .dsc."""
import argparse
import hashlib
from pathlib import Path


def source_descriptor(path):
    fields = {}
    field = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("-----BEGIN PGP SIGNATURE-----"):
            break
        if not line:
            field = None
        elif line[0].isspace() and field:
            fields[field].append(line.strip())
        elif ": " in line or line.endswith(":"):
            field, _, value = line.partition(":")
            fields[field] = [value.strip()] if value.strip() else []
    return fields


def complete_source(path, checksums):
    if not checksums:
        return False
    for entry in checksums:
        digest, size, name = entry.split()
        if Path(name).name != name:
            return False
        payload = path.parent / name
        if not payload.is_file() or payload.stat().st_size != int(size):
            return False
        with payload.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                return False
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("source_dirs", nargs="+", type=Path)
    args = parser.parse_args()

    required = set()
    for line in args.manifest.read_text().splitlines():
        source, version, _, _ = line.split("|")
        required.add((source, version))
    if not required:
        parser.error("the manifest is empty")

    verified = set()
    for directory in args.source_dirs:
        for path in directory.rglob("*.dsc"):
            fields = source_descriptor(path)
            pair = (fields["Source"][0], fields["Version"][0])
            if pair in required and pair not in verified and complete_source(
                path, fields.get("Checksums-Sha256", [])
            ):
                verified.add(pair)

    for source, version in sorted(required - verified):
        print(f"Missing or incomplete: {source} {version}")
    print(f"Verified {len(verified)} of {len(required)} source/version pairs.")
    return int(verified != required)


if __name__ == "__main__":
    raise SystemExit(main())
