#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check live Bluejay resources and emit the packaged GPU overlay."""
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
cmu_path = (r/'__symbols__'/'cmu_top').read_bytes().rstrip(b'\0').decode()
assert cmu_path == '/soc@0/clock-controller@1e080000'
cmu = r / cmu_path.lstrip('/')
assert int.from_bytes((cmu/'#clock-cells').read_bytes(),'big') == 1
print(Path('/usr/share/pixel6a/runtime/gpu.dts').read_text(), end='')
