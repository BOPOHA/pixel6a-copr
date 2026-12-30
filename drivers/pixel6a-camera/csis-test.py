#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test CSI identity and restore the initial power state."""
import fcntl
import os
from pathlib import Path
import subprocess
import time

PARAMS = Path('/sys/module/pixel6a_csis_node/parameters')
DEBUG = Path('/sys/kernel/debug/gs101-csis')
UNITS = ('pixel6a-cpu-guard', 'pixel6a-charge-policy.timer',
         'pixel6a-audio-ready', 'sshd')


def run(*command):
    result = subprocess.run(command, check=True, text=True,
                            capture_output=True, timeout=30)
    if result.stdout:
        print(result.stdout, end='', flush=True)
    return result.stdout.strip()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def read(field):
    return PARAMS.joinpath(field).read_text().strip()


def main():
    require(os.geteuid() == 0 and Path('/.pixel6a-fedora-root').is_file(),
            'Run this test on the Pixel 6a Fedora root filesystem.')
    with open('/run/pixel6a-camera-test.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run('python3', '/usr/libexec/pixel6a/running-kernel.py')
        run('systemctl', 'is-active', '--quiet', *UNITS)
        for name in ('gs101_csis', 'pixel6a_csis_node', 'pixel6a_camera_pmic'):
            require(not Path('/sys/module', name).exists(),
                    f'Remove the existing {name} module first.')
        node = run('modinfo', '-n', 'pixel6a_csis_node')
        receiver = run('modinfo', '-n', 'gs101_csis')
        for name in filter(None, run('modinfo', '-F', 'depends', receiver).split(',')):
            run('modprobe', name)
        try:
            run('insmod', node, 'enable=1')
            require(read('node_ready') == 'Y', 'The CSI node is not ready.')
            run('insmod', receiver, 'allow_probe=1', 'link=4')
            require(Path('/sys/bus/platform/devices/1a440000.csis/driver').exists(),
                    'The CSI receiver did not bind.')
            require(not DEBUG.joinpath('regw').exists(),
                    'The receiver has an unsupported register write interface.')
            for attempt in range(2):
                identity = DEBUG.joinpath('identity').read_text().strip()
                print(identity, flush=True)
                require(identity == 'link=4 version=0x05040000',
                        'The CSI receiver identity differs.')
                if attempt == 0:
                    PARAMS.joinpath('sync').write_text('Y')
                time.sleep(1)
            for field in ('power_on_count', 'power_off_count', 'off_status'):
                print(f'{field}={read(field)}', flush=True)
            require(int(read('power_on_count')) >= 1 and
                    int(read('power_off_count')) >= 2 and read('off_status') == '0',
                    'The CSI runtime power transitions did not pass.')
        finally:
            if Path('/sys/module/gs101_csis').exists():
                run('rmmod', 'gs101_csis')
            if PARAMS.exists():
                PARAMS.joinpath('detach').write_text('Y')
                for field in ('restored', 'context_match', 'after_status', 'test_error'):
                    print(f'{field}={read(field)}', flush=True)
                require(read('restored') == 'Y' and read('context_match') == 'Y' and
                        read('after_status') == '1' and read('test_error') == '0',
                        'The initial CSI power state was not restored.')
                run('rmmod', 'pixel6a_csis_node')
            run('systemctl', 'is-active', '--quiet', *UNITS)
        print('CSI identity, runtime power, and context restoration pass.')


if __name__ == '__main__':
    main()
