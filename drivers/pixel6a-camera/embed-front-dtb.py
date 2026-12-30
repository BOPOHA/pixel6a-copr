#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Convert the public camera test overlay to a C byte array."""
import struct
import sys
from pathlib import Path

source, target = map(Path, sys.argv[1:])
data = source.read_bytes()
if len(data) < 40 or struct.unpack_from('>II', data) != (0xd00dfeed, len(data)):
    raise SystemExit('The camera overlay has an invalid FDT header.')
lines = ['// SPDX-License-Identifier: GPL-2.0-only', 'static unsigned char front_fdt[] = {']
for offset in range(0, len(data), 12):
    lines.append('\t' + ', '.join(f'0x{value:02x}' for value in data[offset:offset+12]) + ',')
lines.append('};')
target.write_text('\n'.join(lines)+'\n')
