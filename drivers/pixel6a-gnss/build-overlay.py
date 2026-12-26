#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Build the manual GNSS Device Tree header."""
from pathlib import Path
import subprocess

subprocess.run(['dtc', '-@', '-I', 'dts', '-O', 'dtb', '-o', 'gnss.dtbo', 'gnss.dtso'], check=True)
data = Path('gnss.dtbo').read_bytes()
rows = [', '.join(f'0x{byte:02x}' for byte in data[index:index + 12])
        for index in range(0, len(data), 12)]
Path('gnss-fdt.h').write_text('static const unsigned char gnss_fdt[] __aligned(8) = {\n'
                            + ',\n'.join(rows) + '\n};\n')
