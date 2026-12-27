#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Prepare a fixed-frequency GPU test from exact live Bluejay phandles."""
from pathlib import Path
import os

assert os.uname().release=='7.3.0-pixel6a.fc45.aarch64'
r=Path('/sys/firmware/devicetree/base')
assert b'google,gs101-bluejay\0' in (r/'compatible').read_bytes()
assert not (r/'soc@0/gpu@1c500000').exists()
assert all(int.from_bytes((r/'soc@0'/n).read_bytes(),'big')==1 for n in ('#address-cells','#size-cells'))
clock=r/'firmware/power-management'
cp=(r/'cpus/cpu@0/clocks').read_bytes()
phandle=int.from_bytes((clock/'phandle').read_bytes(),'big')
assert int.from_bytes(cp[:4],'big')==phandle
assert int.from_bytes((clock/'#clock-cells').read_bytes(),'big')==1
ic=r/'soc@0/interrupt-controller@10400000'
gic=int.from_bytes((ic/'phandle').read_bytes(),'big')
assert int.from_bytes((ic/'#interrupt-cells').read_bytes(),'big')==4
for label, path in (('gic', '/soc@0/interrupt-controller@10400000'),
                    ('acpm_ipc', '/firmware/power-management')):
    assert (r/'__symbols__'/label).read_bytes().rstrip(b'\0').decode() == path
gic = '&gic'
phandle = '&acpm_ipc'
print(f'''// SPDX-License-Identifier: GPL-2.0-only OR MIT
/dts-v1/;
/plugin/;
/ {{
    fragment@0 {{
        target-path = "/soc@0";
        __overlay__ {{
            #address-cells = <1>;
            #size-cells = <1>;
            gpu@1c500000 {{
                compatible = "google,gs101-mali", "arm,mali-valhall-jm";
                reg = <0x1c500000 0x5000>;
                interrupt-parent = <{gic}>;
                interrupts = <0 420 4 0>, <0 421 4 0>, <0 419 4 0>;
                interrupt-names = "job", "mmu", "gpu";
                clocks = <{phandle} 5>, <{phandle} 6>;
                clock-names = "core", "bus";
                assigned-clocks = <{phandle} 5>, <{phandle} 6>;
                assigned-clock-rates = <151000000 302000000>;
                operating-points-v2 = <&gpu_opp>;
                gpu_opp: opp-table {{
                    compatible = "operating-points-v2";
                    opp-151000000 {{ opp-hz = /bits/ 64 <151000000>; }};
                }};
            }};
        }};
    }};
}};
''')
