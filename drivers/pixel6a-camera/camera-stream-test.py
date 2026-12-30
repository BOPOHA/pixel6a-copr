#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Use the checked power owner for one bounded V4L2 session."""
import argparse
import fcntl
import importlib.util
from pathlib import Path
import subprocess
import os
import time

BASE = Path('/usr/libexec/pixel6a')
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
csis = load('csis_test', '/usr/libexec/pixel6a/csis-test.py')
sensor = load('camera_test', '/usr/libexec/pixel6a/camera-test.py')
video = load('video_test', BASE / 'video-buffer-test.py')
original_run = sensor.run

def sensor_run(*command):
    if command[:2] != ('modprobe', sensor.MODULE):
        return original_run(*command)
    args = [arg for arg in command[2:] if not arg.startswith('pattern_test=')]
    args += [f'pattern_test={4 if NAME == "imx363" or AUTOMATIC else 5}']
    if AUTOMATIC:
        args += ["automatic_front=1"]
    proc = subprocess.Popen(['insmod', csis.run('modinfo', '-n', sensor.MODULE), *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    params = Path('/sys/module', sensor.MODULE, 'parameters')
    ready = params / 'session_ready'
    try:
        deadline = time.monotonic() + 12
        while not ready.exists() or ready.read_text().strip() != 'Y':
            if proc.poll() is not None:
                raise RuntimeError(proc.communicate())
            if time.monotonic() > deadline:
                raise RuntimeError('The camera session did not become ready.')
            time.sleep(0.1)
        def wait_idle(label):
            if not AUTOMATIC:
                return
            supply = next(path for path in Path('/sys/class/regulator').glob('regulator.*')
                          if path.joinpath('name').read_text().strip() == 'ldo15s')
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                state = {name: int(params.joinpath(name).read_text()) for name in
                         ('front_requested', 'front_matrix', 'front_gpio_count', 'front_fault')}
                if all(value == 0 for value in state.values()) and supply.joinpath('state').read_text().strip() == 'disabled':
                    print(label + ': front supplies and PMIC control lines are off.', flush=True)
                    return
                time.sleep(0.1)
            raise RuntimeError((label, state, supply.joinpath('state').read_text()))
        wait_idle('Before capture')
        media = [path for path in Path('/dev').glob('media*') if path.name[5:].isdigit()]
        assert len(media) == 1, media
        topology = csis.run('media-ctl', '-d', str(media[0]), '-p')
        line = next(line for line in topology.splitlines() if f'entity ' in line and f'{NAME} ' in line)
        entity = line.split(': ', 1)[1].split(' (', 1)[0]
        _, width, height, pitch = csis.CAPTURE[NAME]
        bayer = 'SBGGR10_1X10' if NAME == 'imx363' else 'SRGGB10_1X10'
        fourcc = 'pBAA' if NAME == 'imx363' else 'pRAA'
        setting = f'"{entity}":0 [fmt:{bayer}/{width}x{height} field:none], "gs101-csis":0 [fmt:{bayer}/{width}x{height} field:none]'
        csis.run('media-ctl', '-d', str(media[0]), '-V', setting)
        node = next(path for path in Path('/sys/class/video4linux').glob('video*') if path.joinpath('name').read_text().strip() == 'gs101-csis-video')
        device = '/dev/' + node.name
        csis.run('v4l2-ctl', '-d', device, f'--set-fmt-video=width={width},height={height},pixelformat={fourcc},bytesperline={pitch}')
        result = subprocess.run(['/usr/libexec/pixel6a-libcamera/cam', '-l'], env={**os.environ, 'LD_LIBRARY_PATH': '/usr/lib64/pixel6a-libcamera'}, text=True, capture_output=True, timeout=10)
        print(result.stdout, result.stderr, flush=True)
        try:
            result = subprocess.run(['/usr/libexec/pixel6a-libcamera/cam', '-c', '1', '-C3', '-s', 'role=viewfinder,width=640,height=480'], env={**os.environ, 'LD_LIBRARY_PATH': '/usr/lib64/pixel6a-libcamera'}, text=True, capture_output=True, timeout=12)
        except subprocess.TimeoutExpired as error:
            print(error.stdout, error.stderr, flush=True)
            print(Path('/sys/kernel/debug/gs101-csis/video').read_text(), flush=True)
            raise
        print(result.stdout, result.stderr, flush=True)
        assert result.returncode == 0, result.returncode
        wait_idle('After libcamera capture')
        gst_env = {**os.environ, 'LD_LIBRARY_PATH': '/usr/lib64/pixel6a-libcamera'}
        result = subprocess.run(['gst-launch-1.0', '-q', 'libcamerasrc', '!', 'video/x-raw,width=640,height=480', '!', 'identity', 'eos-after=3', '!', 'fakesink'], env=gst_env, capture_output=True, text=True, timeout=12)
        print(result.stdout, result.stderr, flush=True)
        assert result.returncode == 0, result.returncode
        print(f'{NAME.upper()}: three GStreamer preview buffers pass.', flush=True)
        wait_idle('After GStreamer capture')
        if NAME == 'imx363':
            subdev = next(path for path in Path('/sys/class/video4linux').glob('v4l-subdev*') if NAME in path.joinpath('name').read_text())
            csis.run('v4l2-ctl', '-d', '/dev/' + subdev.name, '--set-ctrl=horizontal_flip=1,vertical_flip=1')
        csis.run('media-ctl', '-d', str(media[0]), '-V', setting)
        csis.run('v4l2-ctl', '-d', device, f'--set-fmt-video=width={width},height={height},pixelformat={fourcc},bytesperline={pitch}')
        def check_scene(frame, name):
            _, _, height, pitch = csis.CAPTURE[name]
            assert len(frame) == pitch * height and any(frame)
        video.capture(device, NAME, csis.CAPTURE[NAME], check_scene if AUTOMATIC else csis.check_frame)
        wait_idle('After RAW capture')
        print(Path('/sys/kernel/debug/gs101-csis/video').read_text(), flush=True)
    finally:
        if ready.exists() and ready.read_text().strip() == 'Y':
            params.joinpath('session_done').write_text('Y')
        stdout, stderr = proc.communicate(timeout=35)
    if proc.returncode:
        raise RuntimeError(stderr)
    if AUTOMATIC:
        fields = {name: int(params.joinpath(name).read_text()) for name in
                  ('front_requested', 'front_matrix', 'front_gpio_count', 'front_fault', 'front_on_count', 'front_off_count')}
        print('Native front power counters:', fields, flush=True)
        assert all(fields[name] == 0 for name in ('front_requested', 'front_matrix', 'front_gpio_count', 'front_fault'))
        assert fields['front_on_count'] >= 4 and fields['front_off_count'] == fields['front_on_count'] + 1
    counters = Path('/sys/kernel/debug/gs101-csis/dma_counters').read_text()
    print(counters, flush=True)
    assert 'MMU_INT_STATUS=0x00000000' in counters and 'S2MPU_FAULT_STATUS=0x00000000' in counters
    return subprocess.CompletedProcess(command, 0, stdout, stderr)

def main():
    csis.require(os.geteuid() == 0 and Path('/.pixel6a-fedora-root').is_file(),
                 'Run this test on the Pixel 6a Fedora root filesystem.')
    csis.run('python3', '/usr/libexec/pixel6a/running-kernel.py')
    sensor.run = sensor_run
    with open('/run/pixel6a-camera-test.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        csis.check_units()
        csis.run('modprobe', 'system_heap')
        for name in ('gs101_csis', 'pixel6a_csis_node', sensor.MODULE):
            assert not Path('/sys/module', name).exists()
        for name in filter(None, csis.run('modinfo', '-F', 'depends', csis.run('modinfo', '-n', 'gs101_csis')).split(',')):
            csis.run('modprobe', name)
        try:
            csis.run('insmod', csis.run('modinfo', '-n', 'pixel6a_csis_node'), 'enable=1')
            csis.run('insmod', csis.run('modinfo', '-n', 'gs101_csis'), 'allow_probe=1', f'link={csis.CAPTURE[NAME][0]}')
            csis.run('modprobe', NAME, *(['allow_probe=1'] if NAME != 'imx355' else []))
            sensor.main(NAME, pattern='frame' if NAME == 'imx363' else 'capture', lock=lock)
        finally:
            if Path('/sys/module/gs101_csis').exists():
                for attempt in range(30):
                    try:
                        csis.run('rmmod', 'gs101_csis')
                        break
                    except subprocess.CalledProcessError:
                        if attempt == 29:
                            raise
                        time.sleep(0.1)
            if csis.PARAMS.exists():
                csis.PARAMS.joinpath('detach').write_text('Y')
                for field in ('restored', 'context_match', 'after_status', 'test_error'):
                    print(f'{field}={csis.read(field)}', flush=True)
                assert csis.read('restored') == 'Y' and csis.read('context_match') == 'Y'
                assert csis.read('after_status') == '1' and csis.read('test_error') == '0'
                csis.run('rmmod', 'pixel6a_csis_node')
            csis.check_units()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sensor', choices=csis.CAPTURE)
    parser.add_argument('--automatic-front', action='store_true',
                        help='Test native front-camera power and shutdown after each stream.')
    args = parser.parse_args()
    NAME, AUTOMATIC = args.sensor, args.automatic_front
    if AUTOMATIC and NAME != 'imx355':
        parser.error('--automatic-front requires imx355')
    main()
