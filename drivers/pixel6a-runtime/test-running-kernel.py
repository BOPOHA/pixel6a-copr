#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test the kernel guard before GNSS GPIO access."""
import importlib.util
from pathlib import Path
import struct
import unittest

spec = importlib.util.spec_from_file_location('running_kernel', Path(__file__).with_name('running-kernel.py'))
kernel = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kernel)


def note(name, value, kind):
    return (struct.pack('<III', len(name), len(value), kind)
            + name + bytes(-len(name) % 4) + value + bytes(-len(value) % 4))


class KernelTests(unittest.TestCase):
    def test_matching_image_after_another_note(self):
        build = note(b'GNU\0', b'kernel-build', 3)
        notes = note(b'Linux\0', b'other', 1) + build
        kernel.verify_kernel(notes, b'Image prefix' + build + b'Image suffix')

    def test_other_gnu_id_does_not_match(self):
        running = note(b'GNU\0', b'running-kernel', 3)
        installed = note(b'GNU\0', b'installed-kernel', 3)
        with self.assertRaisesRegex(ValueError, 'differs'):
            kernel.verify_kernel(running, installed)

    def test_truncated_note(self):
        with self.assertRaisesRegex(ValueError, 'invalid'):
            kernel.build_note(note(b'GNU\0', b'kernel-build', 3)[:-1])

    def test_missing_build_id(self):
        with self.assertRaisesRegex(ValueError, 'no GNU'):
            kernel.build_note(note(b'Linux\0', b'other', 1))

    def test_wrong_note_type(self):
        with self.assertRaisesRegex(ValueError, 'no GNU'):
            kernel.build_note(note(b'GNU\0', b'not-a-build-id', 1))

    def test_empty_build_id(self):
        with self.assertRaisesRegex(ValueError, 'no GNU'):
            kernel.build_note(note(b'GNU\0', b'', 3))


if __name__ == '__main__':
    unittest.main()
