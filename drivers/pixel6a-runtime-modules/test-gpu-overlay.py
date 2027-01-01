#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check the actual live-DT validator and packaged GPU overlay."""
from pathlib import Path
import contextlib
import io
import os
import subprocess
import tempfile
from unittest.mock import patch
from types import SimpleNamespace

source = Path(__file__).with_name('prepare-gpu-overlay.py').read_text()
real_path = Path
cases = 0
with tempfile.TemporaryDirectory(dir='/tmp', prefix='pixel6a-gpu-overlay-') as directory:
    root = real_path(directory)
    base = root / 'dt'
    cells = lambda n: n.to_bytes(4, 'big')
    values = {
       'compatible': b'google,gs101-bluejay\0',
       'soc@0/#address-cells': cells(1), 'soc@0/#size-cells': cells(1),
       'firmware/power-management/phandle': cells(123),
       'firmware/power-management/#clock-cells': cells(1),
       'cpus/cpu@0/clocks': cells(123) + cells(0),
       'soc@0/interrupt-controller@10400000/phandle': cells(456),
       'soc@0/interrupt-controller@10400000/#interrupt-cells': cells(4),
       '__symbols__/gic': b'/soc@0/interrupt-controller@10400000\0',
       '__symbols__/acpm_ipc': b'/firmware/power-management\0',
       '__symbols__/cmu_top': b'/soc@0/clock-controller@1e080000\0',
       'soc@0/clock-controller@1e080000/#clock-cells': cells(1),
    }
    for name, data in values.items():
        file = base / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)

    def path(name):
        if str(name) == '/sys/firmware/devicetree/base':
            return base
        if str(name) == '/usr/share/pixel6a/runtime/gpu.dts':
            return real_path(__file__).with_name('gpu.dts')
        return real_path(name)

    def run(valid):
        output = io.StringIO()
        with patch('pathlib.Path', side_effect=path), patch('os.uname', return_value=SimpleNamespace(release='7.3.0-pixel6a.fc45.aarch64')), contextlib.redirect_stdout(output):
            try:
                exec(compile(source, 'actual-prepare-gpu-overlay.py', 'exec'), {})
            except (AssertionError, FileNotFoundError):
                assert not valid
                return
        assert valid
        dts = root / 'generated.dts'
        dts.write_text(output.getvalue())
        dtb = root / 'generated.dtb'
        subprocess.run(['dtc', '-@', '-I', 'dts', '-O', 'dtb', '-o', str(dtb), str(dts)], check=True)
        assert dtb.read_bytes() == real_path(__file__).with_name('gpu.dtb').read_bytes()

    run(True)
    cases += 1
    for name, wrong in [('compatible', b'other-device\0'), ('__symbols__/cmu_top', b'/wrong\0'), ('soc@0/clock-controller@1e080000/#clock-cells', cells(2)), ('cpus/cpu@0/clocks', cells(999))]:
        (base / name).write_bytes(wrong)
        run(False)
        (base / name).write_bytes(values[name])
        cases += 1
    (base / 'soc@0/gpu@1c500000').mkdir()
    run(False)
    cases += 1
print(f'{cases} actual GPU overlay checks pass.')
