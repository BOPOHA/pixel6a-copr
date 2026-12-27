#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check the running kernel against the installed kernel image."""
import os
from pathlib import Path
import struct


def build_note(notes):
    start = 0
    while start + 12 <= len(notes):
        namesize, datasize, kind = struct.unpack_from('<III', notes, start)
        name_start = start + 12
        data_start = name_start + ((namesize + 3) & ~3)
        end = data_start + ((datasize + 3) & ~3)
        if end > len(notes):
            raise ValueError('The running kernel notes are invalid.')
        if kind == 3 and notes[name_start:name_start + namesize] == b'GNU\0' and datasize:
            return notes[start:end]
        start = end
    raise ValueError('The running kernel has no GNU build ID.')


def verify_kernel(notes, image):
    if build_note(notes) not in image:
        raise ValueError('The running kernel differs from the installed image. Reboot with the matching boot image.')


def main():
    image = Path('/usr/lib/modules') / os.uname().release / 'vmlinuz'
    verify_kernel(Path('/sys/kernel/notes').read_bytes(), image.read_bytes())
    print('The running kernel matches the installed image.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from None
