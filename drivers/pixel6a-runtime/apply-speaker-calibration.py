#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Apply verified factory calibration to protected DSP memory only."""
import pathlib
import re
import struct
import subprocess
import sys

data = pathlib.Path(sys.argv[1]).read_bytes()
if len(data) != 48:
    raise SystemExit('The factory calibration record count failed.')
records = [struct.unpack_from('<6I', data, offset) for offset in (0, 24)]
for resistance, status, checksum, ambient, amp_gain, digital_gain in records:
    if resistance in (0, 0xfffffd, 0xfffffe) or status != 1:
        raise SystemExit('The factory calibration status failed.')
    if checksum != (resistance + status) & 0xffffffff:
        raise SystemExit('The factory calibration checksum failed.')

def mixer(action, name, value=None):
    args = ['amixer', '-D', 'hw:0', action, 'name=' + name]
    if value is not None:
        args.append(value)
    result = subprocess.run(args, capture_output=True, text=True, timeout=10)
    if result.returncode:
        raise SystemExit('The protected DSP control operation failed: ' + action + ' ' + name)
    return result.stdout

for prefix, record in zip(('', 'R '), records):
    if 'values=off' not in mixer('cget', prefix + 'Main AMP Enable Switch'):
        raise SystemExit('Disable speaker output before calibration.')
    for field, index in (('CAL_R', 0), ('CAL_AMBIENT', 3),
                         ('CAL_CHECKSUM', 2), ('CAL_SET_STATUS', 1)):
        name = prefix + 'DSP1 Protection cd ' + field
        raw = record[index].to_bytes(4, 'big')
        mixer('cset', name, ','.join(f'0x{byte:02x}' for byte in raw))
        result = mixer('cget', name)
        match = re.search(r': values=(.*)', result)
        actual = bytes(int(word, 16) for word in match[1].strip().split(',')) if match else b''
        if actual != raw:
            raise SystemExit('The protected DSP calibration readback failed.')
pathlib.Path('/run/pixel6a-speaker-calibration-ready').write_text('verified\n')
pathlib.Path('/run/pixel6a-speaker-calibration-ready').chmod(0o644)
print('Both protected DSP calibration readback checks pass. Speaker output is disabled.')
