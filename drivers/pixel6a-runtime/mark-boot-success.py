#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Confirm the healthy installed Pixel 6a boot slot."""
import fcntl
import os
from pathlib import Path
import platform
import re
import stat
import struct
import subprocess
import sys

SIZE = 8192
SLOTS = 48
SUCCESSFUL = 2
ACTIVE = 4


def select_slot(data, supplied=None):
    if len(data) != SIZE:
        raise ValueError('Expected an 8192-byte Pixel devinfo record.')
    magic, major, minor = struct.unpack_from('<IHH', data)
    if magic != 0x49564544 or major != 3 or minor < 3:
        raise ValueError('Use the checked Pixel DEVI version 3.3 or later.')
    active = []
    for slot in (0, 1):
        retry, flags = data[SLOTS + 4 * slot:SLOTS + 4 * slot + 2]
        if retry > 3 or flags & 0xf0:
            raise ValueError('The Pixel slot record is unsupported.')
        if flags & ACTIVE:
            if flags & 1:
                raise ValueError('The active Pixel slot is unbootable.')
            active.append(slot)
    if len(active) != 1:
        raise ValueError('Expected one active Pixel boot slot.')
    slot = active[0]
    if supplied is not None and supplied != slot:
        raise ValueError('The running slot differs from the active Pixel slot.')
    return slot


def verify_kernel(boot, kernel):
    with boot.open('rb') as image, kernel.open('rb') as reference:
        header = image.read(1584)
        if (len(header) != 1584 or header[:8] != b'ANDROID!'
                or struct.unpack_from('<I', header, 40)[0] != 4
                or struct.unpack_from('<I', header, 20)[0] != 1584):
            raise ValueError('Use the installed Android boot image with header version 4.')
        size = struct.unpack_from('<I', header, 8)[0]
        if not 0 < size <= 64 * 1024 * 1024 or size != kernel.stat().st_size:
            raise ValueError('The installed boot kernel size differs from the running kernel package.')
        arguments = header[44:1580].split(b'\0', 1)[0].decode('ascii').split()
        if [word for word in arguments if word.startswith('root=')] != ['root=PARTLABEL=userdata']:
            raise ValueError('Use the installed userdata boot image.')
        image.seek(4096)
        while size:
            length = min(size, 1024 * 1024)
            if image.read(length) != reference.read(length):
                raise ValueError('The installed boot kernel differs from the running kernel package.')
            size -= length


def mark_success(fd, before, slot):
    if select_slot(before) != slot or os.pread(fd, SIZE, 0) != before:
        raise ValueError('The Pixel slot record changed before confirmation.')
    offset = SLOTS + 4 * slot + 1
    if before[offset] & SUCCESSFUL:
        return False
    expected = before[:offset] + bytes((before[offset] | SUCCESSFUL,)) + before[offset + 1:]
    if os.pwrite(fd, expected[offset:offset + 1], offset) != 1:
        raise OSError('The Pixel success flag write is incomplete.')
    os.fsync(fd)
    if os.pread(fd, SIZE, 0) != expected:
        raise ValueError('The Pixel success flag readback differs from the expected record.')
    return True


def confirm_device(fd, before, slot):
    if before[SLOTS + 4 * slot + 1] & SUCCESSFUL:
        return mark_success(fd, before, slot)
    readonly = struct.unpack('<I', fcntl.ioctl(fd, 0x125e, bytes(4)))[0]
    if readonly not in (0, 1):
        raise ValueError('The devinfo read-only state is unsupported.')
    try:
        if readonly:
            fcntl.ioctl(fd, 0x125d, struct.pack('<I', 0))
            if struct.unpack('<I', fcntl.ioctl(fd, 0x125e, bytes(4)))[0] != 0:
                raise ValueError('The devinfo partition is still read-only.')
        return mark_success(fd, before, slot)
    finally:
        if readonly:
            fcntl.ioctl(fd, 0x125d, struct.pack('<I', 1))
            if struct.unpack('<I', fcntl.ioctl(fd, 0x125e, bytes(4)))[0] != 1:
                raise ValueError('The devinfo read-only state was not restored.')


def check_system():
    if os.geteuid() != 0 or not Path('/.pixel6a-fedora-root').is_file():
        raise ValueError('Use the Fedora boot success service.')
    compatible = Path('/sys/firmware/devicetree/base/compatible').read_bytes().split(b'\0')
    if b'google,gs101-bluejay' not in compatible:
        raise ValueError('Use a Pixel 6a Bluejay device.')
    arguments = Path('/proc/cmdline').read_text().split()
    roots = [word for word in arguments if word.startswith('root=')]
    if not roots or roots[-1] != 'root=PARTLABEL=userdata' or 'rd.pixel6a.ram=1' in arguments:
        raise ValueError('Use a normal Fedora userdata boot.')
    filesystem, source = subprocess.check_output(
        ['findmnt', '-rn', '-o', 'FSTYPE,SOURCE', '--target', '/'], text=True).split()
    if (filesystem != 'ext4' or not stat.S_ISBLK(os.stat(source).st_mode)
            or os.stat(source).st_rdev != os.stat('/dev/disk/by-partlabel/userdata').st_rdev):
        raise ValueError('The Fedora root must be the userdata partition.')
    for unit in ('sshd.service', 'greetd.service', 'pixel6a-cpu-guard.service',
                 'pixel6a-charge-policy.timer', 'pixel6a-audio-ready.service'):
        subprocess.run(['systemctl', 'is-active', '--quiet', unit], check=True)
    for unit in ('gnome-session-initialized.target', 'mobi.phosh.Shell.service'):
        subprocess.run(['runuser', '-u', 'pixel6a', '--', 'env',
                        'XDG_RUNTIME_DIR=/run/user/1000',
                        'DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus',
                        'systemctl', '--user', 'is-active', '--quiet', unit], check=True)
    values = [word.split('=', 1)[1] for word in arguments
              if word.startswith('androidboot.slot_suffix=')]
    bootconfig = Path('/proc/bootconfig')
    if not values and bootconfig.is_file():
        values = re.findall(r'^androidboot\.slot_suffix\s*=\s*"?([^"\s]+)"?\s*$',
                            bootconfig.read_text(), re.MULTILINE)
    if values and values[-1] not in ('_a', '_b'):
        raise ValueError('The Android boot slot is unsupported.')
    return ('_a', '_b').index(values[-1]) if values else None


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ('check', 'mark'):
        raise ValueError('Usage: mark-boot-success.py check|mark')
    supplied = check_system()
    writing = sys.argv[1] == 'mark'
    flags = (os.O_RDWR | os.O_DSYNC) if writing else os.O_RDONLY
    fd = os.open('/dev/disk/by-partlabel/devinfo', flags | os.O_CLOEXEC)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX if writing else fcntl.LOCK_SH)
        if (not stat.S_ISBLK(os.fstat(fd).st_mode)
                or struct.unpack('<Q', fcntl.ioctl(fd, 0x80081272, bytes(8)))[0] != SIZE):
            raise ValueError('Use the checked 8192-byte Pixel devinfo partition.')
        before = os.pread(fd, SIZE, 0)
        slot = select_slot(before, supplied)
        verify_kernel(Path('/dev/disk/by-partlabel/boot_' + 'ab'[slot]),
                      Path('/usr/lib/modules') / platform.release() / 'Image.lz4')
        if writing:
            changed = confirm_device(fd, before, slot)
            result = 'confirmed' if changed else 'already confirmed'
        else:
            result = 'confirmed' if before[SLOTS + 4 * slot + 1] & SUCCESSFUL else 'not confirmed'
        print('Pixel boot slot ' + 'ab'[slot] + ' is ' + result + '.')
    finally:
        os.close(fd)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(str(error)) from None
