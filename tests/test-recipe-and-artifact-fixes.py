#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 CIP-Core Xfce contributors

import hashlib
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
RESET = ROOT / "recipes-support/factory-reset-helper/files"
HOOK = (ROOT / "recipes-initramfs/initramfs-factory-reset-hook/files/"
        "factory-reset-script.tmpl")


class RecipeAndArtifactTests(unittest.TestCase):
    def setUp(self):
        self.work = Path(self.enterContext(TemporaryDirectory()))
        self.env = {
            "PATH": f"{self.work}:/usr/bin:/bin",
            "FIXTURE_DIR": str(self.work),
        }

    def stub(self, name, body):
        path = self.work / name
        path.write_text(f"#!/bin/sh\n{body}\n")
        path.chmod(0o755)

    def run_command(self, *args):
        return subprocess.run(args, cwd=self.work, env=self.env, capture_output=True,
                              text=True, timeout=10)

    def test_failed_marker_removal_is_never_reported_as_consumed(self):
        self.env.update(FACTORY_RESET_MARKER=".reset", FACTORY_RESET_MARKER_STORAGE_DEVICE="/dev/mock")
        self.stub("findmnt", 'printf "%s\\n" "$FIXTURE_DIR"')
        self.stub("rm", "exit 1")
        marker = self.work / ".reset"
        marker.touch()
        command = ("sh", RESET / "get-factory-reset-file.sh.tmpl", "--delete")
        result = self.run_command(*command)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertTrue(marker.exists())
        (self.work / "rm").unlink()
        result = self.run_command(*command)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "factory-reset was triggered")
        self.assertFalse(marker.exists())

    def test_reset_hook_does_not_act_on_failed_helper_output(self):
        self.stub("get-factory-reset.sh", "echo 'factory-reset was triggered'; exit 1")
        self.stub("dd", 'touch "$FIXTURE_DIR/wrote-device"; exit 99')
        functions = self.work / "functions"
        functions.write_text(
            'wait_30sec_for_condition() { "$1"; }\n'
            'log_warning_msg() { echo "$*" >&2; }\n'
            'log_begin_msg() { echo "$*" >&2; }\n'
            'start_watchdog() { touch "$FIXTURE_DIR/started-reset"; }\n'
        )
        config = self.work / "config"
        config.write_text('INITRAMFS_FACTORY_RESET_DEVICES=/dev/null\n')
        # Exercise the hook without a real block device or initramfs.
        hook = self.work / "hook"
        hook.write_text(
            HOOK.read_text()
            .replace("/usr/share/factory-reset/reset-env", str(config))
            .replace("/scripts/cip-initramfs-functions", str(functions))
            .replace("/usr/sbin/get-factory-reset.sh", str(self.work / "get-factory-reset.sh"))
            .replace('-b "$partition"', '-e "$partition"')
        )
        result = self.run_command("sh", hook)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Could not consume the factory reset request", result.stderr)
        self.assertFalse((self.work / "started-reset").exists())
        self.assertFalse((self.work / "wrote-device").exists())

    def test_wic_deploy_retry_replaces_a_stale_archive(self):
        self.stub("aws", 'printf "%s\\n" "$*" >> "$FIXTURE_DIR/uploads"')
        self.stub("zstd", 'cat "$3"')
        images = self.work / "build/tmp/deploy/images/test-target"
        images.mkdir(parents=True)
        base = images / "cip-core-image-cip-core-trixie-test-target"
        base.with_suffix(".wic").write_bytes(b"current image")
        base.with_suffix(".wic.bmap").touch()
        archive = base.with_suffix(".wic.zst")
        archive.write_bytes(b"old image")
        args = ("sh", ROOT / "scripts/deploy-cip-core.sh", "trixie", "test-target",
                "none", "disable", "none", "fixture", "wic", "build1")
        for _ in range(2):
            result = self.run_command(*args)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(archive.read_bytes(), b"current image")
        self.assertEqual(len((self.work / "uploads").read_text().splitlines()), 4)
        self.stub("zstd", "printf incomplete; exit 1")
        result = self.run_command(*args)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(archive.read_bytes(), b"current image")
        self.assertEqual(list(images.glob("*.zst.*")), [])

    def test_bad_source_descriptors_do_not_hide_a_valid_copy(self):
        manifest = self.work / "image.manifest"
        manifest.write_text("test|1|test:amd64|1\n")
        source = self.work / "source"
        source.mkdir()
        (source / "empty.dsc").touch()
        (source / "malformed.dsc").write_text("Source: test\nVersion: 1\nChecksums-Sha256: bad\n")
        command = (sys.executable, ROOT / "scripts/check-wic-sources.py", manifest, source)
        result = self.run_command(*command)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Missing or incomplete: test 1", result.stdout)
        payload = b"valid source"
        (source / "test.tar.xz").write_bytes(payload)
        (source / "test.dsc").write_text(
            "Source: test\nVersion: 1\nChecksums-Sha256:\n"
            f" {hashlib.sha256(payload).hexdigest()} {len(payload)} test.tar.xz\n"
        )
        result = self.run_command(*command)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Verified 1 of 1", result.stdout)


if __name__ == "__main__":
    unittest.main()
