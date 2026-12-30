#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check a camera sensor ID and restore its recorded hardware state."""
import argparse
from contextlib import nullcontext
import fcntl
import os
import re
import subprocess
from pathlib import Path

CONTROLLER = Path('/sys/kernel/debug/pinctrl/10840000.pinctrl-samsung-pinctrl')
SENSORS = {
    'imx355': (0, 0x0355, '109100c0', ('gpp5-0', 'gpp4-0', 'gpp4-1')),
    'imx386': (1, 0x0386, '109200c0', ('gpp3-0', 'gpp6-0', 'gpp6-1')),
    'imx363': (2, 0x0363, '109000c0', ('gpp9-0', 'gpp2-0', 'gpp2-1')),
}
FIELDS = ('CON', 'DAT', 'PUD', 'DRV', 'CON_PDN', 'PUD_PDN')
UNITS = ('pixel6a-cpu-guard.service', 'pixel6a-charge-policy.timer',
         'pixel6a-audio-ready.service', 'sshd.service')
MODULE = 'pixel6a_camera_pmic'


def run(*command):
    return subprocess.run(command, check=True, text=True, capture_output=True, timeout=30)


def read_pins(pins):
    lines = CONTROLLER.joinpath('pins').read_text().splitlines()
    return {pin: next(line for line in lines if f'({pin}) ' in line) for pin in pins}


def configs(line):
    values = [int(re.search(rf'\b{field}\(0x([0-9a-f]+)\)', line).group(1), 16)
              for field in FIELDS]
    return values, ','.join(str((value << 8) | index) for index, value in enumerate(values))


def check_units():
    for unit in UNITS:
        run('systemctl', 'is-active', '--quiet', unit)


def prepare(name):
    index, _, usi, pins = SENSORS[name]
    if Path('/sys/module', MODULE).exists():
        raise RuntimeError('Remove the existing manual camera test module first.')
    before = read_pins(pins)
    mux = CONTROLLER.joinpath('pinmux-pins').read_text().splitlines()
    for pin in pins:
        row = next(line for line in mux if f'({pin}):' in line)
        if '(MUX UNCLAIMED) (GPIO UNCLAIMED)' not in row:
            raise RuntimeError(f'The {pin} pin is in use.')
    saved = [configs(before[pin]) for pin in pins]
    if saved[0][0] != [0, 0, 1, 0, 2, 1]:
        raise RuntimeError('The clock pin has an unsupported initial state.')
    for values, _ in saved[1:]:
        if values[0] not in (0, 3) or values[1] != 0 or values[2] not in (0, 1, 3) or values[3:] != [0, 2, 1]:
            raise RuntimeError('An I2C pin has an unsupported initial state.')
    supply = next(path for path in Path('/sys/class/regulator').glob('regulator.*')
                  if path.joinpath('name').read_text().strip() == 'ldo15s')
    if supply.joinpath('state').read_text().strip() != 'disabled':
        raise RuntimeError('The camera I/O supply is in use.')
    base = Path('/sys/firmware/devicetree/base/soc@0', f'usi@{usi}')
    if base.joinpath('status').read_bytes().rstrip(b'\0') != b'disabled':
        raise RuntimeError('The camera controller is in use.')
    command = ['modprobe', MODULE, 'enable=1', 'identify=1', f'sensor={index}']
    command += [f'{field}={saved[index][1]}' for index, field in enumerate(
                ('restore_mclk', 'restore_scl', 'restore_sda'))]
    return command, {'pins': pins, 'before': before, 'supply': str(supply), 'base': str(base)}


def check_restored(state):
    if read_pins(state['pins']) != state['before']:
        raise RuntimeError('The saved camera pin state was not restored.')
    if Path(state['supply'], 'state').read_text().strip() != 'disabled':
        raise RuntimeError('The camera I/O supply was not restored.')
    if Path(state['base'], 'status').read_bytes().rstrip(b'\0') != b'disabled':
        raise RuntimeError('The camera controller was not restored.')


def main(name='imx355', pattern=None, lock=None):
    index, chip_id, usi, pins = SENSORS[name]
    if pattern and (name not in SENSORS or not Path('/sys/module/gs101_csis').exists()):
        raise RuntimeError('The sensor pattern test needs the manual CSI receiver.')
    if pattern and (name == 'imx363') != (pattern == 'frame'):
        raise RuntimeError('IMX363 supports the manual frame test only.')
    if os.geteuid() != 0 or not Path('/.pixel6a-fedora-root').is_file():
        raise RuntimeError('Run this test on the Pixel 6a Fedora root filesystem.')
    with (open('/run/pixel6a-camera-test.lock', 'w') if lock is None else nullcontext(lock)) as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run('python3', '/usr/libexec/pixel6a/running-kernel.py')
        check_units()
        command, state = prepare(name)
        try:
            if pattern:
                command += [f'pattern_test={3 if pattern == "frame" else 1 if pattern == "stream" else 2}']
            result = run(*command)
            if result.stderr:
                print(result.stderr, end='')
            params = Path('/sys/module', MODULE, 'parameters')
            if int(params.joinpath('sensor_id').read_text()) != chip_id:
                raise RuntimeError(f'The sensor ID differs from {name.upper()}.')
            if params.joinpath('restored').read_text().strip() != 'Y':
                raise RuntimeError('The PMIC GPIO state was not restored.')
            print(f'{name.upper()} sensor ID: 0x{chip_id:04x}.')
        finally:
            if Path('/sys/module', MODULE).exists():
                run('rmmod', MODULE)
            check_restored(state)
            check_units()
            print('Camera supply, pin, controller, and service restoration pass.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sensor', choices=SENSORS, default='imx355')
    parser.add_argument('--pattern', choices=('stream', 'capture', 'frame'))
    args = parser.parse_args()
    main(args.sensor, args.pattern)
