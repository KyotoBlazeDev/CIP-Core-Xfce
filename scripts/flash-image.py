#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 CIP-Core Xfce contributors

"""Write a WIC or ISO to an explicitly confirmed removable disk."""

import argparse
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time


def disk_identity(device):
    info = device.stat()
    if not stat.S_ISBLK(info.st_mode):
        raise ValueError("Destination must be a block device.")
    sysfs = Path(f"/sys/dev/block/{os.major(info.st_rdev)}:{os.minor(info.st_rdev)}")
    return info.st_rdev, (sysfs / "diskseq").read_text().strip()


def inspect_destination(device):
    if device.parent != Path("/dev/disk/by-id") or not device.is_symlink():
        raise ValueError("Select a whole disk via its /dev/disk/by-id symlink.")

    identity = disk_identity(device)
    result = subprocess.check_output(
        ["lsblk", "--json", "--tree", "--bytes", "--output",
         "TYPE,TRAN,RM,RO,SIZE,MODEL,SERIAL,MOUNTPOINTS,MAJ:MIN", "--", device]
    )
    (disk,) = json.loads(result)["blockdevices"]
    number = identity[0]
    if disk["maj:min"] != f"{os.major(number)}:{os.minor(number)}":
        raise ValueError("Destination identity changed during inspection.")
    if disk["type"] != "disk" or not (disk["rm"] or disk["tran"] == "usb"):
        raise ValueError("Select a whole removable or USB disk.")
    busy_partition = any(
        node["type"] != "part" or any(node["mountpoints"] or []) or node.get("children")
        for node in disk.get("children", [])
    )
    if disk["ro"] or any(disk["mountpoints"] or []) or busy_partition:
        raise ValueError("Destination is read-only, mounted, or in use.")
    return identity, disk


def authorize(device, confirmation):
    if confirmation is None:
        if os.environ.get("CI") or not sys.stdin.isatty():
            raise ValueError("Non-interactive flashing requires --confirm-device BY_ID_NAME.")
        print(f"Type {device.name} to erase this disk: ", end="", file=sys.stderr, flush=True)
        with open("/dev/tty", encoding="utf-8") as terminal:
            confirmation = terminal.readline().rstrip("\n")
    if confirmation != device.name:
        raise ValueError("Flashing cancelled: destination confirmation did not match.")
    print(f"Erase authorized for {device.name!r}.", file=sys.stderr)


def write_image(source, destination, total):
    terminal = sys.stderr.isatty()
    interval = 1 if terminal else 10
    written = 0
    next_update = 0
    while True:
        now = time.monotonic()
        if now >= next_update or written == total:
            percentage = written * 100 // total
            ending = "\r" if terminal and written < total else "\n"
            print(f"Writing: {written:,} / {total:,} bytes ({percentage}%)",
                  end=ending, file=sys.stderr, flush=True)
            next_update = now + interval
        if written == total:
            break
        chunk = source.read(min(total - written, 1024 * 1024))
        if not chunk:
            if terminal:
                print(file=sys.stderr)
            raise ValueError("Source image was truncated during the write.")
        destination.write(chunk)
        written += len(chunk)

    print("Flushing USB writes. Keep the device connected.", file=sys.stderr, flush=True)
    destination.flush()
    os.fsync(destination.fileno())


def flash(image, device, confirmation):
    if image.suffix not in {".wic", ".iso"} or not image.is_file():
        raise ValueError("Provide a regular, uncompressed .wic or .iso image.")
    with image.open("rb") as source:
        image_info = os.fstat(source.fileno())
        identity, disk = inspect_destination(device)
        if not stat.S_ISREG(image_info.st_mode) or not 0 < image_info.st_size <= disk["size"]:
            raise ValueError("The image must be a non-empty regular file that fits on the disk.")

        print(
            f"WARNING: Writing {str(image)!r} will overwrite the partition table and "
            f"destroy data on {str(device)!r} ({device.resolve()}, "
            f"model {disk['model']!r}, serial {disk['serial']!r}, {disk['size']} bytes).",
            file=sys.stderr,
        )
        authorize(device, confirmation)
        if inspect_destination(device) != (identity, disk):
            raise ValueError("Destination changed after confirmation.")

        # Linux refuses an exclusive block-device open when the disk is in use.
        fd = os.open(device, os.O_WRONLY | os.O_EXCL | os.O_CLOEXEC)
        with os.fdopen(fd, "wb") as destination:
            opened_device = os.fstat(destination.fileno())
            if (not stat.S_ISBLK(opened_device.st_mode)
                    or opened_device.st_rdev != identity[0]
                    or disk_identity(device) != identity):
                raise ValueError("Destination changed while opening it.")
            write_image(source, destination, image_info.st_size)
    print(f"Image written and flushed to {device}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("device", type=Path, help="whole-disk /dev/disk/by-id symlink")
    parser.add_argument("--confirm-device", metavar="BY_ID_NAME",
                        help="authorize erasing this exact by-id basename")
    args = parser.parse_args()
    try:
        flash(args.image, args.device, args.confirm_device)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
