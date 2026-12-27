#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Prepare a DSI test overlay from exact live Bluejay phandles."""
from pathlib import Path
import os
import re

kernel = os.uname().release
assert kernel == '7.3.0-pixel6a.fc45.aarch64'
assert os.uname().release == kernel
root = Path('/sys/firmware/devicetree/base')
assert b'google,gs101-bluejay\0' in (root / 'compatible').read_bytes()
assert all(int.from_bytes((root / 'soc@0' / name).read_bytes(), 'big') == 1
           for name in ('#address-cells', '#size-cells'))
assert not (root / 'soc@0/dsi@1c2c0000').exists()
assert not (root / 'soc@0/system-controller@1c221000').exists()
full = os.environ.get('PIXEL6A_DISPLAY_COMPONENTS', '0')
assert full in {'0', '1'}


def phandle(path):
    node = root / path.lstrip('/')
    result = int.from_bytes((node / 'phandle').read_bytes(), 'big')
    assert 0 < result < 0xffffffff
    labels = {'/soc@0/interrupt-controller@10400000': 'gic',
              '/soc@0/pinctrl@10c40000/gpp24-gpio-bank': 'gpp24',
              '/soc@0/clock-controller@1c000000': 'cmu_dpu',
              '/soc@0/system-controller@17460000': 'pmu_system_controller',
              '/soc@0/pinctrl@10840000/disp-te-pri-on-pins': 'disp_te_pri_on',
              '/soc@0/pinctrl@10840000/disp-te-pri-off-pins': 'disp_te_pri_off',
              '/firmware/power-management/pmic-1/regulators/ldo22m': 's2mpg10_ldo22m'}
    label = labels[path]
    assert (root / '__symbols__' / label).read_bytes().rstrip(b'\0').decode() == path
    return '&' + label


gpio_path = (root / '__symbols__/gpp24').read_bytes().rstrip(b'\0').decode()
assert gpio_path == '/soc@0/pinctrl@10c40000/gpp24-gpio-bank'
gpio = phandle(gpio_path)
clock_path = '/soc@0/clock-controller@1c000000'
assert b'google,gs101-cmu-dpu\0' in (root / clock_path.lstrip('/') / 'compatible').read_bytes()
clock = phandle(clock_path)
vci_path = '/firmware/power-management/pmic-1/regulators/ldo22m'
assert (root / vci_path.lstrip('/') / 'regulator-name').read_bytes() == b'vci_disp\0'
for name in ('regulator-min-microvolt', 'regulator-max-microvolt'):
    assert int.from_bytes((root / vci_path.lstrip('/') / name).read_bytes(), 'big') == 3025000
vci = phandle(vci_path)
pmu_path = '/soc@0/system-controller@17460000'
assert (root / 'soc@0/phy@14704000/samsung,pmu-syscon').read_bytes()[:4] == (root / pmu_path.lstrip('/') / 'phandle').read_bytes()
pmu = phandle(pmu_path)
te_paths = tuple('/soc@0/pinctrl@10840000/disp-te-pri-' + state + '-pins'
                 for state in ('on', 'off'))
for path, function in zip(te_paths, (15, 0)):
    node = root / path.lstrip('/')
    assert (node / 'samsung,pins').read_bytes() == b'gpp0-3\0'
    assert int.from_bytes((node / 'samsung,pin-function').read_bytes(), 'big') == function
te_on, te_off = map(phandle, te_paths)
header = Path('/usr/share/pixel6a/runtime/google,gs101.h')
definitions = dict(re.findall(r'^#define\s+(CLK_\w+)\s+(\d+)\s*$', header.read_text(), re.M))
names = ('PCLK', 'CLK_DPU_BUSP_CLK', 'CLK_DPU_BUSD_CLK', 'DPUF_ACLK_DMA', 'DPUF_ACLK_DPP')
ids = [int(definitions['CLK_GOUT_DPU_' + name]) for name in names]
assert ids == [3, 21, 20, 6, 7]
clocks = ', '.join(f'<{clock} {value}>' for value in ids)
extra = ''
if full == '1':
    paths = ('dpp@1c0b0000', 'display-controller@1c300000',
             'sysmmu@1c100000', 'sysmmu@1c110000', 'sysmmu@1c120000')
    assert all(not (root / 'soc@0' / name).exists() for name in paths)
    gic = phandle('/soc@0/interrupt-controller@10400000')
    assert int.from_bytes((root / 'soc@0/interrupt-controller@10400000/#interrupt-cells').read_bytes(), 'big') == 4
    gates = [int(definitions[f'CLK_GOUT_DPU_SYSMMU_DPUD{i}_CLK_S1']) for i in range(3)]
    assert gates == [28, 30, 32]
    extra = '\n'.join(f'''            mmu{i}: sysmmu@{address:x} {{
                compatible = "samsung,sysmmu-v8";
                reg = <0x{address:x} 0x10000>;
                interrupt-parent = <{gic}>;
                interrupts = <0 {irq} 4 0>;
                #iommu-cells = <0>;
                qos = <15>;
                port-name = "DPU {i}";
                clocks = <{clock} {gate}>;
                clock-names = "gate";
            }};''' for i, address, irq, gate in zip(range(3),
                (0x1c100000, 0x1c110000, 0x1c120000), (370, 373, 376), gates))
    extra += f'''
            dpp@1c0b0000 {{
                compatible = "google,gs101-dpp";
                reg = <0x1c0b0000 0x1000>, <0x1c0d0000 0x1000>;
                reg-names = "dma", "dpp";
                clocks = {clocks};
                clock-names = "pclk", "busp", "busd", "aclk_dma", "aclk_dpp";
            }};
            display-controller@1c300000 {{
                compatible = "google,gs101-decon";
                reg = <0x1c300000 0x6000>, <0x1c310000 0x6000>,
                      <0x1c320000 0x10000>, <0x1c330000 0x6000>,
                      <0x1c200000 0x4000>, <0x1c220000 0x1000>;
                reg-names = "main", "win", "sub", "wincon", "cmu-disp", "sysreg-disp";
                interrupt-parent = <{gic}>;
                interrupts = <0 338 4 0>, <0 337 4 0>, <0 336 4 0>;
                interrupt-names = "frame_start", "frame_done", "extra";
                clocks = {clocks};
                clock-names = "pclk", "busp", "busd", "aclk_dma", "aclk_dpp";
                iommus = <&mmu0>, <&mmu1>, <&mmu2>;
            }};
'''

print(f'''// SPDX-License-Identifier: GPL-2.0-only OR MIT
/dts-v1/;
/plugin/;
/ {{
    fragment@0 {{
        target-path = "/soc@0";
        __overlay__ {{
            #address-cells = <1>;
            #size-cells = <1>;
{extra}            disp_sysreg: system-controller@1c221000 {{
                compatible = "samsung,exynos9-disp_ss", "syscon";
                reg = <0x1c221000 0x10>;
                reg-names = "sys";
            }};
            dsi@1c2c0000 {{
                compatible = "google,gs101-dsim";
                reg = <0x1c2c0000 0x300>, <0x1c2e0100 0x700>, <0x1c2e0000 0x100>;
                reg-names = "dsi", "dphy", "dphy-bias";
                samsung,pmu-syscon = <{pmu}>;
                samsung,disp-sysreg = <&disp_sysreg>;
                pinctrl-names = "hw_te_on", "hw_te_off";
                pinctrl-0 = <{te_on}>;
                pinctrl-1 = <{te_off}>;
                clocks = {clocks};
                clock-names = "pclk", "busp", "busd", "aclk_dma", "aclk_dpp";
                #address-cells = <1>;
                #size-cells = <0>;
                status = "okay";
                panel@0 {{
                    compatible = "samsung,s6e3fc3_6a";
                    reg = <0>;
                    reset-gpios = <{gpio} 1 0>;
                    vci-supply = <{vci}>;
                    google,bootloader-initialized;
                }};
            }};
        }};
    }};
}};
''')
