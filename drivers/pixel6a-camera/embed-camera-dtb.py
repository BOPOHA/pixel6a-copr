#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Convert the public camera test overlay to a C byte array."""
import struct
import sys
from pathlib import Path

source, target = map(Path, sys.argv[1:3])
name = target.stem.replace("-fdt", "").replace("-", "_") + "_fdt"
if name not in ("front_fdt", "rear386_fdt", "rear363_fdt", "csis_fdt", "front_stream_fdt", "front_auto_stream_fdt", "rear386_stream_fdt", "rear363_stream_fdt", "rear363_auto_stream_fdt", "native_stream_fdt"):
    raise SystemExit("The camera overlay name is invalid.")
data = source.read_bytes()
if len(data) < 40 or struct.unpack_from('>II', data) != (0xd00dfeed, len(data)):
    raise SystemExit('The camera overlay has an invalid FDT header.')
lines = ['// SPDX-License-Identifier: GPL-2.0-only', f'static unsigned char {name}[] __aligned(8) = {{']
for offset in range(0, len(data), 12):
    lines.append('\t' + ', '.join(f'0x{value:02x}' for value in data[offset:offset+12]) + ',')
lines.append('};')
target.write_text('\n'.join(lines)+'\n')
