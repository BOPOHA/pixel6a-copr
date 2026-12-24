#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Build the checked Device Tree headers for the kernel modules."""
from pathlib import Path
import subprocess

for source, header, array in (
    ('thermal.dts', 'thermal-fdt.h', 'thermal_fdt'),
    ('gsa.dts', 'gsa-fdt.h', 'gsa_fdt'),
    ('bluetooth.dtso', 'bluejay-bluetooth-speed.h', 'bluejay_bt_speed'),
    ('display.dts', 'display-dsi-fdt.h', 'display_dsi_fdt'),
    ('gpu.dts', 'gpu-fdt.h', 'gpu_fdt'),
):
    blob = Path(source).with_suffix('.dtb')
    subprocess.run(['dtc', '-@', '-I', 'dts', '-O', 'dtb', '-o', str(blob), source], check=True)
    data = blob.read_bytes()
    rows = [', '.join(f'0x{byte:02x}' for byte in data[index:index + 12])
            for index in range(0, len(data), 12)]
    Path(header).write_text(f'static const unsigned char {array}[] __aligned(8) = {{\n'
                            + ',\n'.join(rows) + '\n};\n')
