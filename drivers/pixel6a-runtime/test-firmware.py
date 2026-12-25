#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check extraction with synthetic partition metadata and firmware files."""
import hashlib
import importlib.util
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest


def load(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


reader = load('read-stock-vendor')
extractor = load('extract-firmware')


def metadata_image(path, invalid_extent=False):
    partitions = b''.join(struct.pack('<36sIIII', name, 1, first, 2, 0)
                          for name, first in ((b'vendor_a', 0), (b'vendor_b', 2)))
    starts = (64, 66, 65, 1000 if invalid_extent else 67)
    extents = b''.join(struct.pack('<QIQI', 1, 0, start, 0) for start in starts)
    device = struct.pack('<QIIQ36sI', 64, 4096, 0, 65536, b'super', 0)
    tables = partitions + extents + device
    header = bytearray(128)
    struct.pack_into('<IHHI', header, 0, 0x414c5030, 10, 0, 128)
    struct.pack_into('<I', header, 44, len(tables))
    header[48:80] = hashlib.sha256(tables).digest()
    for offset, start, count, stride in ((80, 0, 2, 52), (92, 104, 4, 24),
                                       (104, 200, 0, 48), (116, 200, 1, 64)):
        struct.pack_into('<III', header, offset, start, count, stride)
    header[12:44] = hashlib.sha256(header).digest()
    geometry = bytearray(52)
    struct.pack_into('<II', geometry, 0, 0x616c4467, 52)
    struct.pack_into('<III', geometry, 40, 512, 2, 4096)
    geometry[8:40] = hashlib.sha256(geometry).digest()
    with path.open('wb') as stream:
        stream.truncate(65536)
        for offset in (4096, 8192):
            stream.seek(offset)
            stream.write(geometry)
        for offset in (12288, 12800, 13312, 13824):
            stream.seek(offset)
            stream.write(header + tables)
        for sector, value in ((64, b'A'), (66, b'B'), (65, b'C'), (67, b'D')):
            stream.seek(sector * 512)
            stream.write(value * 512)


class FirmwareTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='pixel6a-firmware-test-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def vendor_image(self, missing=None, bad_mfc=False):
        source = self.root / 'source'
        source.mkdir()
        for target, names in extractor.FILES.items():
            if target == missing:
                continue
            path = source / 'firmware' / names[0]
            path.parent.mkdir(parents=True, exist_ok=True)
            contents = b'test firmware\n'
            if target == 'pixel6a-mfc/mfc_fw.bin' and not bad_mfc:
                contents = bytes(722016)
            path.write_bytes(contents)
        image = self.root / 'vendor.img'
        with image.open('wb') as stream:
            stream.truncate(16 * 1024 * 1024)
        subprocess.run(['mkfs.ext4', '-q', '-F', '-d', str(source), str(image)], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        return image

    def test_extract_aliases_and_skip(self):
        image = self.vendor_image()
        destination = self.root / 'firmware with spaces'
        extractor.install_firmware(image, destination)
        self.assertTrue((destination / extractor.STAMP).is_file())
        for name, target in extractor.ALIASES.items():
            self.assertTrue((destination / name).is_symlink())
            self.assertEqual(os.readlink(destination / name), target)
            self.assertEqual((destination / name).read_bytes(),
                             (destination / name).with_name(target).read_bytes())
        image.unlink()
        extractor.install_firmware(image, destination)

    def test_missing_file_has_no_stamp_or_published_files(self):
        image = self.vendor_image(missing='R-cs35l41-dsp1-spk-prot.bin')
        destination = self.root / 'firmware'
        with self.assertRaisesRegex(ValueError, 'Missing stock firmware'):
            extractor.install_firmware(image, destination)
        self.assertFalse((destination / extractor.STAMP).exists())
        self.assertFalse((destination / 'aoc.bin').exists())

    def test_invalid_mfc_has_no_stamp(self):
        image = self.vendor_image(bad_mfc=True)
        destination = self.root / 'firmware'
        with self.assertRaisesRegex(ValueError, 'MFC firmware size'):
            extractor.install_firmware(image, destination)
        self.assertFalse((destination / extractor.STAMP).exists())

    def test_read_slots_and_preserve_super(self):
        source = self.root / 'super.img'
        metadata_image(source)
        before = source.read_bytes()
        fd = os.open(source, os.O_RDONLY)
        try:
            for slot, expected in ((0, b'A' * 512 + b'B' * 512),
                                   (1, b'C' * 512 + b'D' * 512)):
                name, extents, size = reader.vendor_extents(fd, 65536, slot)
                self.assertEqual(name, ('vendor_a', 'vendor_b')[slot])
                self.assertEqual(size, len(expected))
                output = self.root / name
                reader.copy_vendor(fd, extents, output)
                self.assertEqual(output.read_bytes(), expected)
        finally:
            os.close(fd)
        self.assertEqual(source.read_bytes(), before)

    def test_boot_slot_inputs_and_missing_bootconfig(self):
        cmdline, bootconfig = self.root / 'cmdline', self.root / 'bootconfig'
        cmdline.write_text('root=PARTLABEL=userdata bootconfig\n')
        self.assertIsNone(reader.boot_slot(cmdline, bootconfig))
        for suffix, slot in (('_a', 0), ('_b', 1)):
            cmdline.write_text('androidboot.slot_suffix=' + suffix)
            self.assertEqual(reader.boot_slot(cmdline, bootconfig), slot)
            cmdline.write_text('root=PARTLABEL=userdata')
            bootconfig.write_text('androidboot.slot_suffix = "' + suffix + '"\n')
            self.assertEqual(reader.boot_slot(cmdline, bootconfig), slot)
        cmdline.write_text('androidboot.slot_suffix=_c')
        with self.assertRaisesRegex(ValueError, 'unsupported'):
            reader.boot_slot(cmdline, bootconfig)
        cmdline.write_text('root=PARTLABEL=userdata')
        bootconfig.write_text('androidboot.slot_suffix = "_c"\n')
        with self.assertRaisesRegex(ValueError, 'unsupported'):
            reader.boot_slot(cmdline, bootconfig)

    def test_retained_vendor_without_boot_slot(self):
        source = self.root / 'super.img'
        metadata_image(source)
        before = source.read_bytes()
        fd = os.open(source, os.O_RDONLY)
        try:
            self.assertEqual(reader.select_vendor(fd, 65536, None)[0], 'vendor_a')
            self.assertEqual(reader.select_vendor(fd, 65536, 1)[0], 'vendor_b')
        finally:
            os.close(fd)
        self.assertEqual(before, source.read_bytes())
        # Without a supplied slot, invalid slot-a metadata permits checked slot-b data.
        with source.open('r+b') as stream:
            for offset in (12288, 13312):
                stream.seek(offset)
                stream.write(b'bad!')
        modified = source.read_bytes()
        fd = os.open(source, os.O_RDONLY)
        try:
            self.assertEqual(reader.select_vendor(fd, 65536, None)[0], 'vendor_b')
            with self.assertRaisesRegex(ValueError, 'No checked retained vendor'):
                reader.select_vendor(fd, 65536, 0)
        finally:
            os.close(fd)
        self.assertEqual(modified, source.read_bytes())

    def test_backup_metadata_and_invalid_checksums(self):
        source = self.root / 'super.img'
        metadata_image(source)
        with source.open('r+b') as stream:
            stream.seek(12288)
            stream.write(b'bad!')
        fd = os.open(source, os.O_RDONLY)
        try:
            self.assertEqual(reader.vendor_extents(fd, 65536, 0)[0], 'vendor_a')
        finally:
            os.close(fd)
        with source.open('r+b') as stream:
            stream.seek(13312 + 48)
            stream.write(bytes(32))
        fd = os.open(source, os.O_RDONLY)
        try:
            with self.assertRaisesRegex(ValueError, 'No valid vendor metadata'):
                reader.vendor_extents(fd, 65536, 0)
        finally:
            os.close(fd)

    def test_extent_bounds(self):
        source = self.root / 'super.img'
        metadata_image(source, invalid_extent=True)
        fd = os.open(source, os.O_RDONLY)
        try:
            with self.assertRaisesRegex(ValueError, 'valid linear source'):
                reader.vendor_extents(fd, 65536, 1)
        finally:
            os.close(fd)


if __name__ == '__main__':
    unittest.main()
