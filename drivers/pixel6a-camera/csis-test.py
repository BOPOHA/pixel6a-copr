#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test CSI identity and restore the initial power state."""
import argparse
import importlib.util
import fcntl
import os
from pathlib import Path
import subprocess
import time

PARAMS = Path('/sys/module/pixel6a_csis_node/parameters')
DEBUG = Path('/sys/kernel/debug/gs101-csis')
CAPTURE = {'imx355': (4, 3280, 2464, 4112),
           'imx386': (1, 4032, 3016, 5040),
           'imx363': (0, 4032, 3024, 5040)}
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


def check_units():
    for unit in UNITS:
        run('systemctl', 'is-active', '--quiet', unit)


def read(field):
    return PARAMS.joinpath(field).read_text().strip()


def check_frame(frame, sensor):
    _, width, height, stride = CAPTURE[sensor]
    require(len(frame) == stride * height, 'The RAW10 frame size differs.')
    if sensor == 'imx363':
        require(any(frame), 'The main rear frame buffer is empty.')
        print('IMX363 RAW10 frame size and nonempty buffer pass. Image quality is not checked.', flush=True)
        return
    expected = ((1023, 1023, 0, 0, 1023, 1023, 0, 0),
                (1023, 1023, 1023, 1023, 0, 0, 0, 0),
                (1023, 1023, 1023, 1023, 0, 0, 0, 0),
                (1023, 0, 1023, 0, 1023, 0, 1023, 0))
    for row in (0, 1, height // 2, height // 2 + 1, height - 2, height - 1):
        for phase in range(2):
            for bar in range(8):
                column = bar * (width // 8) + 200 + phase
                offset = row * stride + (column // 4) * 5
                pixel = ((frame[offset + column % 4] << 2) |
                         ((frame[offset + 4] >> (2 * (column % 4))) & 3))
                require(pixel == expected[(row % 2) * 2 + phase][bar],
                        'A color-bar pixel differs.')
    print(f'{sensor.upper()} RAW10 size and 96 Bayer color-bar samples pass.', flush=True)


def main(capture=None, output=None):
    link = CAPTURE[capture][0] if capture else 4
    require(output is None or capture, 'The output option needs sensor capture.')
    require(output is None or output.is_absolute(), 'Use an absolute output path.')
    require(os.geteuid() == 0 and Path('/.pixel6a-fedora-root').is_file(),
            'Run this test on the Pixel 6a Fedora root filesystem.')
    with open('/run/pixel6a-camera-test.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run('python3', '/usr/libexec/pixel6a/running-kernel.py')
        check_units()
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
            run('insmod', receiver, 'allow_probe=1', f'link={link}')
            require(Path('/sys/bus/platform/devices/1a440000.csis/driver').exists(),
                    'The CSI receiver did not bind.')
            require(not DEBUG.joinpath('regw').exists(),
                    'The receiver has an unsupported register write interface.')
            if capture:
                run('modprobe', capture, *(['allow_probe=1'] if capture != 'imx355' else []))
                spec = importlib.util.spec_from_file_location(
                    'pixel6a_camera_test', Path(__file__).with_name('camera-test.py'))
                sensor_test = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(sensor_test)
                sensor_test.main(capture, pattern='frame' if capture == 'imx363' else 'capture', lock=lock)
                counters = DEBUG.joinpath('dma_counters').read_text()
                print(counters, end='', flush=True)
                require('MMU_INT_STATUS=0x00000000' in counters and
                        'S2MPU_FAULT_STATUS=0x00000000' in counters and
                        'FRAME_END0' in counters and
                        'unvollständig' not in counters and 'ÜBERLAUF' not in counters and
                        'Sturm' not in counters,
                        'The DMA frame or memory checks did not pass.')
                frame = DEBUG.joinpath('frame').read_bytes()
                check_frame(frame, capture)
                if output is not None:
                    with open(output, 'xb') as target:
                        os.fchmod(target.fileno(), 0o600)
                        target.write(frame)
                    print(f'Wrote the test frame to {output}.', flush=True)
            for attempt in range(2):
                identity = DEBUG.joinpath('identity').read_text().strip()
                print(identity, flush=True)
                require(identity == f'link={link} version=0x05040000',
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
            check_units()
        print('CSI identity, runtime power, and context restoration pass.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', choices=CAPTURE)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    main(args.capture, args.output)
