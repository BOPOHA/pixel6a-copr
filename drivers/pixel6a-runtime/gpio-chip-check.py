#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Read GPIO chip information without a line request."""
import fcntl
import glob
import os
import struct

matches = []
for path in glob.glob('/dev/gpiochip*'):
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
    try:
        data = bytearray(68)
        fcntl.ioctl(descriptor, 0x8044B401, data, True)
        name, label, lines = struct.unpack('32s32sI', data)
        label = label.split(b'\0', 1)[0].decode()
        if label == 's2mpg11-gpio':
            assert lines == 6, lines
            matches.append(path)
            print(f'{path}: {label}, {lines} lines.')
    finally:
        os.close(descriptor)
assert len(matches) == 1, matches
