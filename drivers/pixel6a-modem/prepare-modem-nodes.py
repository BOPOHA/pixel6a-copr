#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Prepare manual modem overlays from the native Bluejay Device Tree."""
from pathlib import Path
import argparse
import os
import re

root = Path('/sys/firmware/devicetree/base')
parser = argparse.ArgumentParser()
parser.add_argument('stage', choices=('spi', 'bus', 'cpif'))
args = parser.parse_args()
assert os.uname().release == '7.3.0-pixel6a.fc45.aarch64'
assert b'google,gs101-bluejay\0' in (root / 'compatible').read_bytes()
if args.stage != 'spi':
    assert (root / 'soc@0/clock-controller@11800000/compatible').read_bytes() == b'google,gs101-cmu-hsi1\0'
assert not (root / 'cpif').exists()
spi_path = '/soc@0/usi@10d200c0/spi@10d20000'


def phandle(path):
    data = (root / path.lstrip('/') / 'phandle').read_bytes()
    assert len(data) == 4
    value = int.from_bytes(data, 'big')
    assert 0 < value < 0xffffffff
    return value


def symbol(name, expected):
    path = (root / '__symbols__' / name).read_bytes().rstrip(b'\0').decode()
    assert path == expected
    return phandle(path)


if args.stage in ('spi', 'bus'):
    if args.stage == 'bus':
        assert (root / 'soc@0/pcie@11920000/status').read_bytes() == b'disabled\0'
    assert (root / spi_path.lstrip('/') / 'status').read_bytes() == b'disabled\0'
    spi_bus = symbol('spi9_bus', '/soc@0/pinctrl@10c40000/spi9-bus-pins')
    spi_cs = symbol('spi9_cs_func', '/soc@0/pinctrl@10c40000/spi9-cs-func-pins')
    pci_fragment = '''    fragment@0 {
        target-path = "/soc@0/pcie@11920000";
        __overlay__ { status = "okay"; };
    };''' if args.stage == 'bus' else ''
    print(f'''// SPDX-License-Identifier: GPL-2.0-only OR MIT
/dts-v1/;
/plugin/;
/ {{
{pci_fragment}
    fragment@1 {{
        target-path = "/soc@0/usi@10d200c0";
        __overlay__ {{ samsung,mode = <2>; status = "okay"; }};
    }};
    fragment@2 {{
        target-path = "{spi_path}";
        __overlay__ {{
            #address-cells = <1>;
            #size-cells = <0>;
            status = "okay";
            pinctrl-0 = <{spi_bus} {spi_cs}>;
            cpboot_spi@0 {{
                compatible = "samsung,exynos-cp-spi";
                reg = <0>;
                spi-max-frequency = <2150000>;
                controller-data {{ samsung,spi-feedback-delay = <0>; }};
            }};
        }};
    }};
}};''')
else:
    assert (root / 'soc@0/pcie@11920000/status').read_bytes() == b'okay\0'
    masters = [p for p in Path('/sys/class/spi_master').iterdir()
               if (p / 'of_node').resolve() == root / spi_path.lstrip('/')]
    assert len(masters) == 1
    spi_number = int(masters[0].name.removeprefix('spi'))
    text = Path('/usr/share/pixel6a/modem/cpif.dts.in').read_text()
    regions = ('f0000000', 'f6200000', 'e8000000', 'ee000000')
    names = ('CP_RMEM', 'CP_MSI_RMEM', 'CP_RMEM_1', 'CP_RMEM_2')
    for name, address in sorted(zip(names, regions), key=lambda item: -len(item[0])):
        text = text.replace(name, str(phandle('/reserved-memory/modem-memory@' + address)))
    banks = {'gph0': '/soc@0/pinctrl@11840000/gph0-gpio-bank',
             'gph1': '/soc@0/pinctrl@11840000/gph1-gpio-bank',
             'gpa8': '/soc@0/pinctrl@174e0000/gpa8-gpio-bank',
             'gpa9': '/soc@0/pinctrl@174d0000/gpa9-gpio-bank'}
    pins = (('ap2cp_wake_up', 'gph0', 2), ('ap2cp_dump_noti', 'gph0', 3),
            ('ap2cp_cp_pwr_on', 'gph1', 0), ('ap2cp_pda_active', 'gph1', 1),
            ('ap2cp_nreset_n', 'gph1', 3), ('cp2ap_wake_up', 'gpa8', 4),
            ('cp2ap_cp_ps_hold', 'gpa9', 5), ('cp2ap_phone_active', 'gpa8', 5))
    props = '\n'.join(f'gpio_{name}-gpios = <{symbol(bank, banks[bank])} {pin} 1>;'
                      for name, bank, pin in pins)
    text = text.replace('cpif {', 'cpif {\n' + props, 1)
    text = re.sub(r'cpboot_spi_bus_num = <9>;', f'cpboot_spi_bus_num = <{spi_number}>;', text)
    print(text)
