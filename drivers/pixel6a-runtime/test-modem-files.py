#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check private modem state and extraction failure handling."""
import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("modem_files", Path(__file__).with_name("prepare-modem-files.py"))
files = importlib.util.module_from_spec(spec)
spec.loader.exec_module(files)


class ModemFileTests(unittest.TestCase):
    def test_reject_extracted_symlink(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "link").symlink_to("/etc/passwd")
            with self.assertRaises(ValueError):
                files.validate_tree(root)

    def test_preserve_saved_nv_and_reject_bad_size(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "run"
            base = Path(temporary) / "state"
            root.mkdir()
            saved = base / "state/efs"
            saved.mkdir(parents=True)
            for name in ("nv_normal.bin", "nv_protected.bin"):
                (root / name).write_bytes(b"a" * 524288)
                (saved / name).write_bytes(b"b" * 120000)
            with patch.object(files, "ROOT", root), patch.object(files, "BASE", base):
                files.prepare_state()
                self.assertEqual((root / "nv_normal.bin").read_bytes(), b"a" * 524288)
                self.assertEqual((saved / "nv_normal.bin").read_bytes(), b"b" * 120000)
                (saved / "nv_normal.bin").write_bytes(b"")
                with self.assertRaises(ValueError):
                    files.prepare_state()

    def test_failed_extraction_keeps_previous_cache(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "run"
            base = Path(temporary) / "state"
            root.mkdir()
            (base / "stock").mkdir(parents=True)
            (base / "stock/previous").write_text("keep")
            (root / "modem.bin").write_bytes(b"synthetic modem input")
            with patch.object(files, "ROOT", root), patch.object(files, "BASE", base), \
                    patch.object(files.subprocess, "run", side_effect=OSError("Test extraction failure.")):
                with self.assertRaises(OSError):
                    files.prepare_stock()
            self.assertEqual((base / "stock/previous").read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
