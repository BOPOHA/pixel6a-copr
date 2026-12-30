#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check the front sensor ID and restore its recorded hardware state."""
import fcntl
import os
import re
import subprocess
from pathlib import Path

CONTROLLER = Path('/sys/kernel/debug/pinctrl/10840000.pinctrl-samsung-pinctrl')
PINS = ('gpp5-0', 'gpp4-0', 'gpp4-1')
FIELDS = ('CON', 'DAT', 'PUD', 'DRV', 'CON_PDN', 'PUD_PDN')
UNITS = ('pixel6a-cpu-guard.service', 'pixel6a-charge-policy.timer',
         'pixel6a-audio-ready.service', 'sshd.service')
MODULE = 'pixel6a_camera_pmic'


def run(*command):
    return subprocess.run(command, check=True, text=True, capture_output=True, timeout=30)


def read_pins():
    lines = CONTROLLER.joinpath('pins').read_text().splitlines()
    return {pin: next(line for line in lines if f'({pin}) ' in line) for pin in PINS}


def configs(line):
    values = [int(re.search(rf'\b{field}\(0x([0-9a-f]+)\)', line).group(1), 16)
              for field in FIELDS]
    return values, ','.join(str((value << 8) | index) for index, value in enumerate(values))


def check_units():
    for unit in UNITS:
        run('systemctl', 'is-active', '--quiet', unit)


def main():
    if os.geteuid() != 0 or not Path('/.pixel6a-fedora-root').is_file():
        raise RuntimeError('Run this test on the Pixel 6a Fedora root filesystem.')
    with open('/run/pixel6a-camera-test.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run('python3', '/usr/libexec/pixel6a/running-kernel.py')
        check_units()
        if Path('/sys/module', MODULE).exists():
            raise RuntimeError('Remove the existing manual camera test module first.')
        before = read_pins()
        mux = CONTROLLER.joinpath('pinmux-pins').read_text().splitlines()
        for pin in PINS:
            row = next(line for line in mux if f'({pin}):' in line)
            if '(MUX UNCLAIMED) (GPIO UNCLAIMED)' not in row:
                raise RuntimeError(f'The {pin} pin is in use.')
        saved = [configs(before[pin]) for pin in PINS]
        if saved[0][0] != [0, 0, 1, 0, 2, 1]:
            raise RuntimeError('The clock pin has an unsupported initial state.')
        for values, _ in saved[1:]:
            if values[0] not in (0, 3) or values[1] != 0 or values[2] not in (0, 1, 3) or values[3:] != [0, 2, 1]:
                raise RuntimeError('An I2C pin has an unsupported initial state.')
        supply = next(path for path in Path('/sys/class/regulator').glob('regulator.*')
                      if path.joinpath('name').read_text().strip() == 'ldo15s')
        if supply.joinpath('state').read_text().strip() != 'disabled':
            raise RuntimeError('The camera I/O supply is in use.')
        base = Path('/sys/firmware/devicetree/base/soc@0/usi@109100c0')
        if base.joinpath('status').read_bytes().rstrip(b'\0') != b'disabled':
            raise RuntimeError('The camera controller is in use.')
        try:
            command = ['modprobe', MODULE, 'enable=1', 'identify=1']
            command += [f'{name}={saved[index][1]}' for index, name in enumerate(
                        ('restore_mclk', 'restore_scl', 'restore_sda'))]
            result = run(*command)
            if result.stderr:
                print(result.stderr, end='')
            params = Path('/sys/module', MODULE, 'parameters')
            if int(params.joinpath('sensor_id').read_text()) != 0x0355:
                raise RuntimeError('The sensor ID differs from IMX355.')
            if params.joinpath('restored').read_text().strip() != 'Y':
                raise RuntimeError('The PMIC GPIO state was not restored.')
            print('Front IMX355 sensor ID: 0x0355.')
        finally:
            if Path('/sys/module', MODULE).exists():
                run('rmmod', MODULE)
            if read_pins() != before:
                raise RuntimeError('The saved camera pin state was not restored.')
            if supply.joinpath('state').read_text().strip() != 'disabled':
                raise RuntimeError('The camera I/O supply was not restored.')
            if base.joinpath('status').read_bytes().rstrip(b'\0') != b'disabled':
                raise RuntimeError('The camera controller was not restored.')
            check_units()
            print('Camera supply, pin, controller, and service restoration pass.')


if __name__ == '__main__':
    main()
