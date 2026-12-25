#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Read the retained vendor image through checked AOSP liblp metadata."""
import fcntl
import hashlib
import os
from pathlib import Path
import re
import stat
import struct
import subprocess
import sys


def read_exact(fd, size, offset):
    data = os.pread(fd, size, offset)
    if len(data) != size:
        raise ValueError('The stock vendor read is incomplete.')
    return data


def check_digest(data, start):
    expected = data[start:start + 32]
    cleared = data[:start] + bytes(32) + data[start + 32:]
    if hashlib.sha256(cleared).digest() != expected:
        raise ValueError('The stock partition metadata checksum failed.')


def vendor_extents(fd, size, slot):
    if slot not in (0, 1):
        raise ValueError('Use boot slot a or b.')
    geometry = None
    for offset in (4096, 8192):
        try:
            candidate = read_exact(fd, 52, offset)
            if struct.unpack_from('<II', candidate) != (0x616c4467, 52):
                raise ValueError('The logical partition geometry is invalid.')
            check_digest(candidate, 8)
            capacity, slots, block_size = struct.unpack_from('<III', candidate, 40)
            if not (512 <= capacity <= 2_000_000 and capacity % 512 == 0
                    and 1 <= slots <= 4 and slot < slots
                    and 512 <= block_size <= 65536 and block_size & (block_size - 1) == 0
                    and 12288 + 2 * capacity * slots <= size):
                raise ValueError('The logical partition geometry exceeds its limits.')
            geometry = (capacity, slots)
            break
        except ValueError:
            continue
    if geometry is None:
        raise ValueError('No valid logical partition geometry is present.')
    capacity, slots = geometry
    errors = []
    for offset in (12288 + slot * capacity, 12288 + (slots + slot) * capacity):
        try:
            data = read_exact(fd, capacity, offset)
            magic, major, minor, header_size = struct.unpack_from('<IHHI', data)
            if magic != 0x414c5030 or major != 10 or minor > 2 or header_size not in (128, 256):
                raise ValueError('The logical partition header is unsupported.')
            check_digest(data[:header_size], 12)
            tables_size = struct.unpack_from('<I', data, 44)[0]
            if tables_size > capacity - header_size:
                raise ValueError('The metadata tables exceed their limits.')
            tables = data[header_size:header_size + tables_size]
            if hashlib.sha256(tables).digest() != data[48:80]:
                raise ValueError('The metadata table checksum failed.')

            def table(descriptor, stride, limit):
                start, count, entry_size = struct.unpack_from('<III', data, descriptor)
                if entry_size != stride or count > limit or start + count * stride > len(tables):
                    raise ValueError('The metadata table entries are invalid.')
                return [tables[start + i * stride:start + (i + 1) * stride]
                        for i in range(count)]

            devices = table(116, 64, 1)
            if len(devices) != 1 or devices[0][24:60].split(b'\0')[0] != b'super':
                raise ValueError('Use one retained super device.')
            first_sector = struct.unpack_from('<Q', devices[0])[0]
            device_size = struct.unpack_from('<Q', devices[0], 16)[0]
            if not (12288 + 2 * capacity * slots <= first_sector * 512
                    and first_sector * 512 < device_size <= size):
                raise ValueError('The super data range is invalid.')
            extents = table(92, 24, 4096)
            name = ('vendor_a', 'vendor_b')[slot]
            matches = [entry for entry in table(80, 52, 128)
                       if entry[:36].split(b'\0')[0] == name.encode('ascii')]
            if len(matches) != 1:
                raise ValueError('The selected stock vendor partition is absent.')
            attributes, first, count, _ = struct.unpack_from('<IIII', matches[0], 36)
            if not attributes & 1 or attributes & 8 or not count or first + count > len(extents):
                raise ValueError('The selected vendor partition is not a valid read-only source.')
            selected = [struct.unpack('<QIQI', entry) for entry in extents[first:first + count]]
            total = sum(sectors * 512 for sectors, _, _, _ in selected)
            if not 0 < total <= 2_000_000_000:
                raise ValueError('The vendor image size exceeds its limits.')
            for sectors, kind, start, source in selected:
                if (not sectors or kind != 0 or source != 0 or start < first_sector
                        or (start + sectors) * 512 > device_size):
                    raise ValueError('The vendor extent is not a valid linear source.')
            return name, selected, total
        except ValueError as error:
            errors.append(str(error))
    raise ValueError('No valid vendor metadata is present: ' + '; '.join(errors))


def copy_vendor(fd, extents, output):
    created = False
    try:
        with output.open('xb') as stream:
            created = True
            os.chmod(output, 0o600)
            for sectors, _, start, _ in extents:
                remaining, offset = sectors * 512, start * 512
                while remaining:
                    length = min(remaining, 4_000_000)
                    stream.write(read_exact(fd, length, offset))
                    remaining -= length
                    offset += length
    except Exception:
        if created:
            output.unlink()
        raise


def boot_slot(cmdline=Path('/proc/cmdline'), bootconfig=Path('/proc/bootconfig')):
    values = [word.split('=', 1)[1] for word in cmdline.read_text().split()
              if word.startswith('androidboot.slot_suffix=')]
    if not values and bootconfig.is_file():
        values = re.findall(r'^androidboot\.slot_suffix\s*=\s*"?([^"\s]+)"?\s*$',
                            bootconfig.read_text(), re.MULTILINE)
    if not values:
        return None
    if values[-1] not in ('_a', '_b'):
        raise ValueError('The boot slot suffix is unsupported.')
    return 0 if values[-1] == '_a' else 1


def select_vendor(fd, size, slot):
    # Fedora can boot without Android bootconfig. Prefer retained vendor_a.
    slots = (0, 1) if slot is None else (slot,)
    errors = []
    for candidate in slots:
        try:
            selected = vendor_extents(fd, size, candidate)
            if slot is None:
                print('The boot slot is absent. Use checked retained ' + selected[0] + '.')
            return selected
        except ValueError as error:
            errors.append(str(error))
    raise ValueError('No checked retained vendor source is present: ' + '; '.join(errors))


def super_device():
    # blkid reads GPT directly. It does not wait for udev coldplug.
    result = subprocess.run(['blkid', '-c', '/dev/null', '-t', 'PARTLABEL=super', '-o', 'device'],
                            capture_output=True, text=True, check=True, timeout=10)
    devices = result.stdout.splitlines()
    if len(devices) != 1:
        raise ValueError('Expected one partition with PARTLABEL=super.')
    return devices[0]


def main():
    if len(sys.argv) != 2:
        raise ValueError('Set one temporary vendor image output path.')
    compatible = Path('/sys/firmware/devicetree/base/compatible').read_bytes().split(b'\0')
    if b'google,gs101-bluejay' not in compatible:
        raise ValueError('Use a Pixel 6a Bluejay device.')
    path = '/dev/disk/by-partlabel/super'
    if not Path(path).exists():
        path = super_device()
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
    try:
        if not stat.S_ISBLK(os.fstat(fd).st_mode):
            raise ValueError('The super source must be a block device.')
        size = struct.unpack('<Q', fcntl.ioctl(fd, 0x80081272, bytes(8)))[0]
        name, extents, total = select_vendor(fd, size, boot_slot())
        copy_vendor(fd, extents, Path(sys.argv[1]))
        print(f'Read {name}: {total} bytes. The super partition remains unchanged.')
    finally:
        os.close(fd)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(str(error)) from None
