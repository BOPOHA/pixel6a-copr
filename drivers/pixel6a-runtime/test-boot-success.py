#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check Pixel slot confirmation with synthetic boot records."""
import importlib.util
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('boot_success', Path(__file__).with_name('mark-boot-success.py'))
helper = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helper)


def record(active=0):
    data = bytearray((index * 37 + 11) % 256 for index in range(8192))
    struct.pack_into('<IHH', data, 0, 0x49564544, 3, 19)
    data[48:52] = bytes((2, 12 if active == 0 else 3, 0xaa, 0x55))
    data[52:56] = bytes((1, 12 if active == 1 else 3, 0x55, 0xaa))
    return bytes(data)


class BootSuccessTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='pixel6a-boot-success-test-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def test_both_slots_change_only_success_bit_and_repeat(self):
        for slot, offset in ((0, 49), (1, 53)):
            with self.subTest(slot=slot):
                before = record(slot)
                path = self.root / ('devinfo-' + str(slot))
                path.write_bytes(before)
                fd = os.open(path, os.O_RDWR)
                try:
                    self.assertEqual(helper.select_slot(before, slot), slot)
                    self.assertTrue(helper.mark_success(fd, before, slot))
                    after = path.read_bytes()
                    self.assertEqual([index for index in range(8192) if before[index] != after[index]], [offset])
                    self.assertEqual(before[offset] ^ after[offset], 2)
                    self.assertFalse(helper.mark_success(fd, after, slot))
                    self.assertEqual(path.read_bytes(), after)
                finally:
                    os.close(fd)

    def test_unknown_versions_and_records(self):
        for offset, value in ((0, b'bad!'), (4, b'\x04\x00'), (6, b'\x02\x00'),
                              (48, b'\x04'), (49, b'\x8c')):
            with self.subTest(offset=offset):
                data = bytearray(record())
                data[offset:offset + len(value)] = value
                with self.assertRaises(ValueError):
                    helper.select_slot(data)
        with self.assertRaises(ValueError):
            helper.select_slot(record()[:128])

    def test_ambiguous_unbootable_and_mismatched_slots(self):
        for first, second in ((0, 0), (4, 4), (5, 0)):
            data = bytearray(record())
            data[49], data[53] = first, second
            with self.assertRaises(ValueError):
                helper.select_slot(data)
        with self.assertRaisesRegex(ValueError, 'differs'):
            helper.select_slot(record(), 1)

    def test_concurrent_change_does_not_set_success(self):
        before = record()
        path = self.root / 'devinfo'
        changed = before[:80] + b'x' + before[81:]
        path.write_bytes(changed)
        fd = os.open(path, os.O_RDWR)
        try:
            with self.assertRaisesRegex(ValueError, 'changed before'):
                helper.mark_success(fd, before, 0)
        finally:
            os.close(fd)
        self.assertEqual(path.read_bytes(), changed)

    def test_short_write_fails_without_confirmation(self):
        before = record()
        path = self.root / 'devinfo'
        path.write_bytes(before)
        fd = os.open(path, os.O_RDWR)
        try:
            with patch.object(helper.os, 'pwrite', return_value=0):
                with self.assertRaisesRegex(OSError, 'incomplete'):
                    helper.mark_success(fd, before, 0)
        finally:
            os.close(fd)
        self.assertEqual(path.read_bytes(), before)

    def test_readback_detects_an_unrelated_change(self):
        before = record()
        path = self.root / 'devinfo'
        path.write_bytes(before)
        fd = os.open(path, os.O_RDWR)
        pwrite = os.pwrite
        def corrupt(fd, data, offset):
            result = pwrite(fd, data, offset)
            pwrite(fd, b'x', 80)
            return result
        try:
            with patch.object(helper.os, 'pwrite', side_effect=corrupt):
                with self.assertRaisesRegex(ValueError, 'readback differs'):
                    helper.mark_success(fd, before, 0)
        finally:
            os.close(fd)

    def test_readonly_state_is_restored_on_success_and_failure(self):
        for fail in (False, True):
            with self.subTest(fail=fail):
                path = self.root / ('devinfo-' + str(fail))
                before = record()
                path.write_bytes(before)
                fd = os.open(path, os.O_RDWR)
                state, changes = [1], []
                def ioctl(fd, request, argument):
                    if request == 0x125e:
                        return struct.pack('<I', state[0])
                    self.assertEqual(request, 0x125d)
                    state[0] = struct.unpack('<I', argument)[0]
                    changes.append(state[0])
                    return 0
                try:
                    with patch.object(helper.fcntl, 'ioctl', side_effect=ioctl):
                        if fail:
                            with patch.object(helper.os, 'pwrite', return_value=0):
                                with self.assertRaises(OSError):
                                    helper.confirm_device(fd, before, 0)
                        else:
                            self.assertTrue(helper.confirm_device(fd, before, 0))
                    self.assertEqual(changes, [0, 1])
                    self.assertEqual(state[0], 1)
                finally:
                    os.close(fd)

    def test_confirmed_slot_does_not_change_readonly_state(self):
        data = bytearray(record())
        data[49] |= 2
        path = self.root / 'devinfo'
        path.write_bytes(data)
        fd = os.open(path, os.O_RDWR)
        try:
            with patch.object(helper.fcntl, 'ioctl') as ioctl:
                self.assertFalse(helper.confirm_device(fd, bytes(data), 0))
                ioctl.assert_not_called()
        finally:
            os.close(fd)
        self.assertEqual(path.read_bytes(), data)

    def test_installed_boot_kernel_and_root(self):
        kernel = self.root / 'Image.lz4'
        kernel.write_bytes(b'checked kernel bytes')
        header = bytearray(4096)
        header[:8] = b'ANDROID!'
        struct.pack_into('<I', header, 8, kernel.stat().st_size)
        struct.pack_into('<I', header, 20, 1584)
        struct.pack_into('<I', header, 40, 4)
        cmdline = b'root=PARTLABEL=userdata reboot=w'
        header[44:44 + len(cmdline)] = cmdline
        boot = self.root / 'boot.img'
        boot.write_bytes(header + kernel.read_bytes())
        helper.verify_kernel(boot, kernel)
        for offset, contents in ((40, struct.pack('<I', 3)),
                                 (44, b'root=PARTLABEL=otherxxx'),
                                 (4096, b'wrong!')):
            with self.subTest(offset=offset):
                data = bytearray(header + kernel.read_bytes())
                data[offset:offset + len(contents)] = contents
                boot.write_bytes(data)
                with self.assertRaises(ValueError):
                    helper.verify_kernel(boot, kernel)


if __name__ == '__main__':
    unittest.main()
