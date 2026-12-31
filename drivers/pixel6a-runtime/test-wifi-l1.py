#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Reject unsafe WLAN L1 startup settings."""
import importlib.util
from pathlib import Path
import struct
import unittest

spec = importlib.util.spec_from_file_location('wifi_l1', Path(__file__).with_name('wifi-l1.py'))
l1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(l1)


def cells(values):
    return struct.pack('>' + str(len(values)) + 'I', *values)


class StartupTests(unittest.TestCase):
    def setUp(self):
        self.properties = {
            'reg': cells((0, 0x14520000, 0x2000, 0, 0x14550000, 0x2000,
                          0, 0x14540000, 0x1000, 0, 0x14800000, 0x301000,
                          0, 0x60ffe000, 0x2000, 0, 0x14500000, 0x1000)),
            'reg-names': b'elbi\0phy\0pcs\0dbi\0config\0ia\0',
            'clock-names': b'dbi\0mstr\0slv\0apb\0udbg\0pcs\0phy\0ref\0uasc-dbi\0'
                           b'uasc-dbi-pclk\0uasc-slv\0uasc-slv-pclk\0sysreg\0ia-aclk\0ia-pclk\0ia\0',
            'clocks': cells(tuple(v for n in (19, 20, 21, 22, 27, 28, 29, 5,
                                             48, 49, 50, 51, 47, 7, 8, 30) for v in (72, n))),
            'clock-provider': cells((72,)),
        }

    def test_checked_configuration(self):
        l1.validate('root=PARTLABEL=userdata pcie_aspm=off', self.properties)

    def test_conflicting_or_missing_aspm(self):
        for cmdline in ('', 'pcie_aspm=force', 'pcie_aspm=off pcie_aspm=force',
                        'pcie_aspm=off pcie_aspm=off', 'pcie_aspm=offx'):
            with self.subTest(cmdline=cmdline), self.assertRaises(ValueError):
                l1.validate(cmdline, self.properties)

    def test_incomplete_properties(self):
        for name, value in self.properties.items():
            for bad in (b'', value[:-1]):
                with self.subTest(name=name, size=len(bad)), self.assertRaises(ValueError):
                    l1.validate('pcie_aspm=off', self.properties | {name: bad})

    def test_wrong_register_or_clock_cell(self):
        for name in ('reg', 'clocks', 'clock-provider'):
            original = l1.cells(self.properties[name])
            for index in range(len(original)):
                changed = list(original)
                changed[index] ^= 1
                with self.subTest(name=name, index=index), self.assertRaises(ValueError):
                    l1.validate('pcie_aspm=off', self.properties | {name: cells(changed)})

    def test_wrong_names(self):
        for name in ('reg-names', 'clock-names'):
            changed = b'wrong\0' + self.properties[name]
            with self.subTest(name=name), self.assertRaises(ValueError):
                l1.validate('pcie_aspm=off', self.properties | {name: changed})


if __name__ == '__main__':
    unittest.main()
