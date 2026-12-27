#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Read stock modem boot inputs without changing stock partitions."""
from pathlib import Path
import os
import re
import shutil
import struct
import subprocess
import tarfile
import zlib

OUT = Path('/run/pixel6a-modem')


def checked(condition, message):
    if not condition:
        raise ValueError(message)


def boot_properties(data):
    checked(len(data) >= 40, 'The stock Device Tree header is too short.')
    header = struct.unpack_from('>10I', data)
    magic, total, structure, strings = header[:4]
    checked(magic == 0xd00dfeed and 40 <= total <= len(data), 'Invalid stock Device Tree header.')
    checked(structure + header[9] <= total and strings + header[8] <= total,
            'Invalid stock Device Tree bounds.')
    names = data[strings:strings + header[8]]
    offset, end, stack, result = structure, structure + header[9], [], {}
    while offset + 4 <= end:
        token = struct.unpack_from('>I', data, offset)[0]
        offset += 4
        if token == 1:
            stop = data.find(b'\0', offset, end)
            checked(stop >= offset, 'Invalid stock Device Tree node.')
            stack.append(data[offset:stop].decode('ascii'))
            offset = (stop + 4) & ~3
        elif token == 2:
            checked(bool(stack), 'Invalid stock Device Tree nesting.')
            stack.pop()
        elif token == 3:
            checked(offset + 8 <= end, 'Invalid stock Device Tree property.')
            size, nameoff = struct.unpack_from('>II', data, offset)
            offset += 8
            checked(nameoff < len(names) and offset + size <= end,
                    'Invalid stock Device Tree property bounds.')
            stop = names.find(b'\0', nameoff)
            checked(stop >= nameoff, 'Invalid stock Device Tree property name.')
            name = names[nameoff:stop].decode('ascii')
            path = '/' + '/'.join(x for x in stack if x)
            if path in ('/chosen/plat', '/chosen/config'):
                result[path + '/' + name] = data[offset:offset + size]
            offset = (offset + size + 3) & ~3
        elif token == 4:
            continue
        elif token == 9:
            return result
        else:
            raise ValueError('Invalid stock Device Tree token.')
    raise ValueError('The stock Device Tree has no end token.')


def dump(device, source, name, size):
    target = OUT / name
    subprocess.run(['debugfs', '-R', f'dump {source} {target}', str(device)],
                   check=True, capture_output=True)
    checked(target.is_file() and target.stat().st_size == size,
            f'Invalid stock input size: {name}.')
    target.chmod(0o600)
    return target


def read_radio(slot):
    device = Path('/dev/disk/by-partlabel/modem_' + slot)
    checked(device.is_block_device(), 'The active stock modem partition is absent.')
    with device.open('rb') as file, tarfile.open(fileobj=file, mode='r:') as archive:
        images = [m for m in archive.getmembers() if m.isfile() and m.name.endswith('.ext4')]
        checked(len(images) == 1, 'Expected one ext4 image in the stock modem archive.')
        member = images[0]
        checked(1024 <= member.size <= 256 * 1024 * 1024,
                'Invalid stock modem archive size.')
        checked(re.fullmatch(r'g5123b-[A-Za-z0-9_.-]+\.ext4', member.name) is not None,
                'The stock radio archive is not for S5123 Bluejay.')
        image = OUT / 'modem.ext4'
        with archive.extractfile(member) as source, image.open('wb') as target:
            head = source.read(4096)
            # The stock tar member can omit the first 1024 ext4 padding bytes.
            if head[56:58] == b'\x53\xef':
                count, = struct.unpack_from('<I', head, 4)
                shift, = struct.unpack_from('<I', head, 24)
                checked(shift <= 6 and count * (1024 << shift) == member.size + 1024,
                        'Invalid stock ext4 padding layout.')
                target.write(bytes(1024))
            else:
                checked(head[1080:1082] == b'\x53\xef', 'Invalid stock ext4 image.')
            target.write(head)
            shutil.copyfileobj(source, target)
        image.chmod(0o600)
        version = member.name[:-5]
    modem = OUT / 'modem.bin'
    subprocess.run(['debugfs', '-R', f'dump /images/{version}/modem.bin {modem}', str(image)],
                   check=True, capture_output=True)
    checked(modem.is_file() and 1024 <= modem.stat().st_size <= 256 * 1024 * 1024,
            'The stock modem image is absent or too large.')
    modem.chmod(0o600)
    with modem.open('rb') as source:
        toc = source.read(1024)
        checked(toc[:12] == b'TOC' + bytes(9), 'Invalid stock modem image table.')
        entries = {}
        table_size = struct.unpack_from('<I', toc, 20)[0]
        checked(32 <= table_size <= len(toc) and table_size % 32 == 0,
                'Invalid stock modem image table size.')
        for index in range(table_size // 32):
            name, offset, address, size, crc, stage = struct.unpack_from('<12s5I', toc, index * 32)
            name = name.split(b'\0', 1)[0]
            if not name:
                break
            name = name.decode('ascii')
            if name:
                checked(name not in entries, 'Duplicate modem image table name.')
                entries[name] = (offset, address, size, crc, stage)
        for name in ('BOOT', 'MAIN', 'VSS', 'APM'):
            checked(name in entries, f'The stock modem image has no {name} section.')
            offset, address, size, crc, stage = entries[name]
            checked(size > 0 and offset >= entries['TOC'][2]
                    and offset + size <= modem.stat().st_size, f'Invalid {name} bounds.')
            if name == 'BOOT':
                checked(size <= 128 * 1024, 'The CP boot transfer is too large.')
            source.seek(offset)
            checksum = 0
            remain = size
            while remain:
                chunk = source.read(min(remain, 1024 * 1024))
                checked(bool(chunk), f'The {name} section is incomplete.')
                checksum = zlib.crc32(chunk, checksum)
                remain -= len(chunk)
            checked(checksum == crc, f'The stock {name} checksum does not match.')
    image.unlink()
    return entries


def prepare_handover(properties, signature):
    data = bytearray(161)
    struct.pack_into('<I', data, 0, 1)
    fields = (('platform', 4), ('major', 12), ('minor', 16), ('modem_sku', 20),
              ('modem_hw', 24), ('rf_sub', 40), ('rfid', 44), ('product', 48),
              ('stage', 52), ('variant', 56))
    for name, offset in fields:
        value = properties.get('/chosen/plat/' + name, b'')
        checked(len(value) == 4, f'The stock Device Tree has no valid {name} field.')
        struct.pack_into('<I', data, offset, int.from_bytes(value, 'big'))
    for name, offset in (('imei1', 64), ('imei2', 80)):
        value = properties.get('/chosen/config/' + name, b'').rstrip(b'\0')
        checked(len(value) == 15 and value.isdigit(), 'Invalid stock CP identity input.')
        data[offset:offset + 15] = value
    checked(len(signature) == 64 and all(c in b'0123456789abcdefABCDEF' for c in signature),
            'Invalid stock CP signature input.')
    data[96:160] = signature
    return data


def main():
    checked(os.geteuid() == 0, 'Run this test on the phone as root.')
    checked(b'google,gs101-bluejay\0' in Path('/proc/device-tree/compatible').read_bytes(),
            'Use a Bluejay phone.')
    OUT.mkdir(mode=0o700, parents=True, exist_ok=True)
    OUT.chmod(0o700)
    properties = boot_properties(Path('/sys/firmware/pixel6a_bootloader_fdt').read_bytes())
    signature = dump('/dev/disk/by-partlabel/persist', '/modem/cpsha', 'cpsha', 64).read_bytes()
    handover = prepare_handover(properties, signature)
    path = OUT / 'handover.bin'
    path.write_bytes(handover)
    path.chmod(0o600)
    # The active Android slot remains a for this RAM test.
    entries = read_radio('a')
    for name, filename in (('NV_NORM', 'nv_normal.bin'), ('NV_PROT', 'nv_protected.bin')):
        checked(name in entries and entries[name][2] == 524288, 'Invalid stock NV image size.')
        # Stock NV sidecar checksums use an undocumented payload format.
        # Check the required transfer size. Keep all stock files unchanged.
        dump('/dev/disk/by-partlabel/efs', '/' + filename, filename, entries[name][2])
    checked('REPLAY' in entries and entries['REPLAY'][2] == 524288, 'Invalid stock replay size.')
    dump('/dev/disk/by-partlabel/modem_userdata', '/replay_region.bin', 'replay_region.bin', 524288)
    print('Stock modem inputs passed. Stock partitions stay unchanged.')


if __name__ == '__main__':
    main()
