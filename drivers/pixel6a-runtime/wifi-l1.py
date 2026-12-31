#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Select WLAN-only L1 before Wi-Fi firmware startup."""
from pathlib import Path
import struct
import subprocess

REG_NAMES = ('elbi', 'phy', 'pcs', 'dbi', 'config', 'ia')
CLOCK_NAMES = ('dbi', 'mstr', 'slv', 'apb', 'udbg', 'pcs', 'phy', 'ref',
               'uasc-dbi', 'uasc-dbi-pclk', 'uasc-slv', 'uasc-slv-pclk',
               'sysreg', 'ia-aclk', 'ia-pclk', 'ia')
CLOCK_IDS = (19, 20, 21, 22, 27, 28, 29, 5, 48, 49, 50, 51, 47, 7, 8, 30)
REGISTERS = (0, 0x14520000, 0x2000, 0, 0x14550000, 0x2000,
             0, 0x14540000, 0x1000, 0, 0x14800000, 0x301000,
             0, 0x60ffe000, 0x2000, 0, 0x14500000, 0x1000)


def names(data):
    if not data.endswith(b'\0'):
        raise ValueError('A device tree name is not terminated.')
    return tuple(data[:-1].decode('ascii').split('\0'))


def cells(data):
    if len(data) % 4:
        raise ValueError('A device tree cell is incomplete.')
    return struct.unpack('>' + str(len(data) // 4) + 'I', data)


def validate(cmdline, properties):
    if [v for v in cmdline.split() if v.startswith('pcie_aspm=')] != ['pcie_aspm=off']:
        raise ValueError('The PCIe controller must own ASPM.')
    if names(properties['reg-names']) != REG_NAMES:
        raise ValueError('The WLAN register names differ.')
    registers = cells(properties['reg'])
    if registers != REGISTERS:
        raise ValueError('The WLAN I/A resource differs.')
    if names(properties['clock-names']) != CLOCK_NAMES:
        raise ValueError('The WLAN clock names differ.')
    clocks = cells(properties['clocks'])
    if len(clocks) != 32 or clocks[1::2] != CLOCK_IDS:
        raise ValueError('The WLAN clock IDs differ.')
    provider = cells(properties['clock-provider'])
    if len(provider) != 1 or not provider[0] or any(v != provider[0] for v in clocks[::2]):
        raise ValueError('The WLAN clock providers differ.')


def main():
    params = Path('/sys/module/pixel6a_vendor_pcie/parameters')
    if (params / 'l1ss_wlan_only').read_text().strip() != 'Y':
        raise SystemExit('The WLAN-only PCIe policy is required.')
    node = Path('/sys/firmware/devicetree/base/pcie@14520000')
    try:
        properties = {name: (node / name).read_bytes() for name in
                      ('reg', 'reg-names', 'clocks', 'clock-names')}
        properties['clock-provider'] = Path(
            '/sys/firmware/devicetree/base/soc@0/clock-controller@14400000/phandle').read_bytes()
        validate(Path('/proc/cmdline').read_text(), properties)
        subprocess.run(['python3', '/usr/libexec/pixel6a/running-kernel.py'], check=True)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        (params / 'l1ss').write_text('N\n')
        print('WLAN L1 stays off: ' + str(error))
        return
    (params / 'l1ss').write_text('Y\n')
    print('WLAN-only L1 is selected. The modem policy stays off.')


if __name__ == '__main__':
    main()
