#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 CIP-Core Xfce contributors

from contextlib import redirect_stderr
import importlib.util
import io
import json
import os
from pathlib import Path
import pty
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
FLASH = ROOT / "scripts/flash-image.py"
RESET = ROOT / "recipes-support/factory-reset-helper/files"

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("flash_image", FLASH)
writer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(writer)


class BuildSafeguards(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(TemporaryDirectory())
        self.work = Path(temp)
        for engine in ("docker", "podman"):
            executable = self.work / engine
            executable.write_text(
                '#!/bin/sh\n'
                'case "$1" in\n'
                '    info) printf "%s\\n" "$MOCK_SECURITY" ;;\n'
                '    run)\n'
                '        for arg do\n'
                '            case "$arg" in -t|-i) echo "Unexpected terminal flag: $arg" >&2; exit 1 ;; esac\n'
                '        done\n'
                '        touch "$KAS_WORK_DIR/container-ran" ;;\n'
                '    *) exit 2 ;;\n'
                'esac\n'
            )
            executable.chmod(0o755)
        identity = self.work / "id"
        identity.write_text('#!/bin/sh\ncase "$1" in -u) echo 1000 ;; *) exec /usr/bin/id "$@" ;; esac\n')
        identity.chmod(0o755)

    def invoke(self, *options, engine="docker", security="", config=ROOT / "kas-cip.yml",
               stdout=subprocess.PIPE):
        env = {
            "PATH": f"{self.work}:/usr/bin:/bin",
            "CI": "true",
            "HOME": str(self.work),
            "KAS_WORK_DIR": str(self.work),
            "KAS_CONTAINER_ENGINE": engine,
            "MOCK_SECURITY": security,
        }
        return subprocess.run(
            [ROOT / "kas-container", *options, "build", config],
            env=env, cwd=self.work, stdin=subprocess.DEVNULL,
            stdout=stdout, stderr=subprocess.PIPE, text=True, timeout=10,
        )

    def test_privileged_build_requires_explicit_ci_authorization(self):
        result = self.invoke("--isar-privileged")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requires --authorize-privileged", result.stderr)
        self.assertIn("Docker daemon socket", result.stderr)
        self.assertIn("docker group", result.stderr)
        self.assertFalse((self.work / "container-ran").exists())

    def test_explicit_authorization_preserves_warning_and_runs(self):
        # Reproduce redirecting stdin to /dev/null from a terminal.
        master, terminal = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, terminal)
        result = self.invoke("--authorize-privileged", "--isar-privileged", stdout=terminal)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("authorized by --authorize-privileged", result.stderr)
        self.assertIn("share the host kernel", result.stderr)
        self.assertTrue((self.work / "container-ran").exists())

    def test_rootless_podman_runs_without_privileged_authorization(self):
        result = self.invoke("--isar-rootless", engine="podman", security="true")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("share the host kernel", result.stderr)
        self.assertTrue((self.work / "container-ran").exists())

    def test_implicit_isar_rootless_on_system_docker_still_requires_authorization(self):
        result = self.invoke()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requires --authorize-privileged", result.stderr)
        self.assertFalse((self.work / "container-ran").exists())

    def test_privileged_config_cannot_fall_back_to_rootful_without_authorization(self):
        config = self.work / "privileged.yml"
        config.write_text("build_system: isar-privileged\n")
        result = self.invoke(security="name=rootless", config=config)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requires --authorize-privileged", result.stderr)
        self.assertFalse((self.work / "container-ran").exists())

    def test_rootless_docker_uses_daemon_security_options(self):
        result = self.invoke(security="name=seccomp,profile=builtin\nname=rootless")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("share the host kernel", result.stderr)
        self.assertTrue((self.work / "container-ran").exists())

    def test_runtime_overrides_require_authorization_even_with_rootless_podman(self):
        result = self.invoke("--runtime-args", "--privileged", engine="podman", security="true")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("requires --authorize-privileged", result.stderr)
        self.assertFalse((self.work / "container-ran").exists())


class FlashSafeguards(unittest.TestCase):
    def setUp(self):
        self.image = Path(self.enterContext(TemporaryDirectory())) / "image.wic"
        self.image.write_bytes(b"test image")
        self.device = Path("/dev/disk/by-id/usb-Test_123")
        self.disk = {
            "size": 1024, "serial": "123", "model": "Test",
            "type": "disk", "rm": True, "ro": False, "tran": "usb",
            "maj:min": "8:0", "mountpoints": [],
        }
        self.destination = ((os.makedev(8, 0), "1"), self.disk)

    def test_refusal_does_not_open_target_for_writing(self):
        for confirmation in (None, "usb-Another_456"):
            with self.subTest(confirmation=confirmation), patch.dict(os.environ, {"CI": "true"}):
                with patch.object(writer, "inspect_destination", return_value=self.destination):
                    with patch.object(writer.os, "open") as target_open:
                        with self.assertRaisesRegex(ValueError, "requires|did not match"):
                            writer.flash(self.image, self.device, confirmation)
                        target_open.assert_not_called()

    def test_destination_is_rechecked_after_explicit_authorization(self):
        changed = ((self.destination[0][0], "2"), self.disk)
        with patch.object(writer, "inspect_destination", side_effect=(self.destination, changed)):
            with patch.object(writer.os, "open") as target_open:
                with self.assertRaisesRegex(ValueError, "changed after confirmation"):
                    writer.flash(self.image, self.device, self.device.name)
                target_open.assert_not_called()

    def test_mounted_partition_is_refused(self):
        self.disk["children"] = [{"type": "part", "mountpoints": ["/media/live"]}]
        with patch.object(Path, "is_symlink", return_value=True):
            with patch.object(writer, "disk_identity", return_value=self.destination[0]):
                with patch.object(writer.subprocess, "check_output",
                                  return_value=json.dumps({"blockdevices": [self.disk]})) as lsblk:
                    with self.assertRaisesRegex(ValueError, "mounted"):
                        writer.inspect_destination(self.device)
                    self.assertIn("--tree", lsblk.call_args.args[0])

    def test_confirmed_destination_is_opened_exclusively(self):
        with patch.object(writer, "inspect_destination", return_value=self.destination):
            with patch.object(writer.os, "open", side_effect=OSError("busy")) as target_open:
                with self.assertRaisesRegex(OSError, "busy"):
                    writer.flash(self.image, self.device, self.device.name)
                target_open.assert_called_once_with(
                    self.device, os.O_WRONLY | os.O_EXCL | os.O_CLOEXEC,
                )

    def test_write_progress_reports_copy_and_flush(self):
        payload = b"x" * (2 * 1024 * 1024)
        output = io.StringIO()
        with (TemporaryDirectory() as work, redirect_stderr(output),
              patch.object(writer.time, "monotonic", side_effect=(1, 12, 13))):
            target = Path(work) / "copy"
            with target.open("wb") as destination:
                writer.write_image(io.BytesIO(payload), destination, len(payload))
            self.assertEqual(target.read_bytes(), payload)
        self.assertEqual(output.getvalue().splitlines(), [
            "Writing: 0 / 2,097,152 bytes (0%)",
            "Writing: 1,048,576 / 2,097,152 bytes (50%)",
            "Writing: 2,097,152 / 2,097,152 bytes (100%)",
            "Flushing USB writes. Keep the device connected.",
        ])


class FactoryResetSafeguards(unittest.TestCase):
    def setUp(self):
        self.work = Path(self.enterContext(TemporaryDirectory()))

    def invoke(self, backend, *args):
        env = {
            "CI": "true",
            "PATH": "/usr/bin:/bin",
            "FACTORY_RESET_MARKER": "reset-marker",
            "FACTORY_RESET_MARKER_STORAGE_DEVICE": "",
        }
        return subprocess.run(
            ["sh", RESET / f"set-factory-reset-{backend}.sh.tmpl", *args],
            cwd=self.work, env=env, stdin=subprocess.DEVNULL,
            capture_output=True, text=True, timeout=10,
        )

    def test_both_backends_refuse_unconfirmed_reset_before_accessing_storage(self):
        for backend in ("file", "efivar"):
            with self.subTest(backend=backend):
                result = self.invoke(backend, "--create")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("requires --create --confirm-reset", result.stderr)
        self.assertFalse((self.work / "reset-marker").exists())

    def test_explicit_reset_writes_marker_and_delete_cancels_it(self):
        result = self.invoke("file", "--create", "--confirm-reset")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("WARNING:", result.stderr)
        self.assertTrue((self.work / "reset-marker").exists())
        result = self.invoke("file", "--delete")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.work / "reset-marker").exists())


if __name__ == "__main__":
    unittest.main()
