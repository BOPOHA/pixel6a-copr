#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Register the front camera with native power control and checked removal."""
import argparse
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import time

BASE = Path('/usr/libexec/pixel6a')
STATE = Path('/run/pixel6a-camera-state.json')
PARAMS = Path('/sys/module/pixel6a_camera_pmic/parameters')

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

camera = load('camera', BASE / 'camera-test.py')
csis = load('csis', BASE / 'csis-test.py')

def read(name):
    return PARAMS.joinpath(name).read_text().strip()

def idle():
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        values = [int(read(name)) for name in ('front_requested', 'front_matrix', 'front_gpio_count', 'front_fault')]
        state = json.loads(STATE.read_text())
        if not any(values) and Path(state['supply'], 'state').read_text().strip() == 'disabled':
            print('Front camera is registered. Sensor supplies and PMIC control lines are off.')
            return
        time.sleep(0.1)
    raise RuntimeError('The front camera did not reach its idle power state.')

def remove_module(name):
    for attempt in range(30):
        result = subprocess.run(['rmmod', name], capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            return
        if attempt == 29:
            raise RuntimeError(result.stderr)
        time.sleep(0.1)

def stop():
    if not STATE.exists():
        if PARAMS.exists():
            raise RuntimeError('The camera state record is absent. Keep the module loaded.')
        return
    state = json.loads(STATE.read_text())
    if PARAMS.exists():
        if read('startup') != 'Y':
            raise RuntimeError('A manual camera session owns the module.')
        if read('startup_active') == 'Y':
            PARAMS.joinpath('detach').write_text('Y')
        if read('startup_active') != 'N' or read('restored') != 'Y':
            raise RuntimeError('Camera removal did not restore the PMIC state.')
        remove_module(camera.MODULE)
    if Path('/sys/module/gs101_csis').exists():
        remove_module('gs101_csis')
    if csis.PARAMS.exists():
        csis.PARAMS.joinpath('detach').write_text('Y')
        for name, expected in (('restored', 'Y'), ('context_match', 'Y'), ('after_status', '1'), ('test_error', '0')):
            if csis.read(name) != expected:
                raise RuntimeError(f'CSI restoration failed: {name}.')
        remove_module('pixel6a_csis_node')
    camera.check_restored(state)
    STATE.unlink()
    print('The camera graph is removed. Supply, pin, controller, and CSI state are restored.')

def start():
    if PARAMS.exists() and read('startup_active') == 'Y':
        print('The front camera is already registered.')
        return
    if STATE.exists():
        raise RuntimeError('A previous camera state record needs checked removal first.')
    csis.run('python3', str(BASE / 'running-kernel.py'))
    csis.check_units()
    for name in ('gs101_csis', 'pixel6a_csis_node', camera.MODULE):
        if Path('/sys/module', name).exists():
            raise RuntimeError(f'The {name} module is already loaded.')
    command, state = camera.prepare('imx355')
    fd = os.open(STATE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w') as output:
        json.dump(state, output)
    try:
        csis.run('modprobe', 'system_heap')
        receiver = csis.run('modinfo', '-n', 'gs101_csis')
        for name in filter(None, csis.run('modinfo', '-F', 'depends', receiver).split(',')):
            csis.run('modprobe', name)
        csis.run('insmod', csis.run('modinfo', '-n', 'pixel6a_csis_node'), 'enable=1')
        csis.run('insmod', receiver, 'allow_probe=1', 'link=4')
        csis.run('modprobe', 'imx355')
        csis.run('insmod', csis.run('modinfo', '-n', camera.MODULE),
                 *command[2:], 'pattern_test=4', 'automatic_front=1', 'startup=1')
        if read('startup_active') != 'Y' or int(read('sensor_id')) != 0x0355:
            raise RuntimeError('The native front camera did not register.')
        idle()
    except BaseException:
        stop()
        raise

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('start', 'stop', 'idle'))
    args = parser.parse_args()
    if os.geteuid() != 0 or not Path('/.pixel6a-fedora-root').is_file():
        raise RuntimeError('Run this command on the Pixel 6a Fedora root filesystem.')
    with open('/run/pixel6a-camera-test.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        {'start': start, 'stop': stop, 'idle': idle}[args.action]()

if __name__ == '__main__':
    main()
