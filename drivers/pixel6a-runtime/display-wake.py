#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Wake the standalone Phosh debug session when the power key is pressed."""
from pathlib import Path
import os
import select
import struct
import subprocess
import time


assert Path('/.pixel6a-fedora-root').exists()
assert os.uname().release == '7.3.0-pixel6a.fc45.aarch64'
assert os.environ.get('DBUS_SESSION_BUS_ADDRESS')
event_format = struct.Struct('@llHHi')
assert event_format.size == 24
devices = []
for event in Path('/sys/class/input').glob('event*'):
    if (event / 'device/name').read_text().strip() != 'gpio-keys':
        continue
    words = (event / 'device/capabilities/key').read_text().split()
    keys = sum(int(word, 16) << (64 * index)
               for index, word in enumerate(reversed(words)))
    if keys & (1 << 116):
        devices.append(Path('/dev/input') / event.name)
assert len(devices) == 1


def screen(method, *args):
    try:
        state = subprocess.run(
            ['systemctl', 'show', 'user.slice', '--property=FreezerState', '--value'],
            capture_output=True, text=True, timeout=1, check=True)
        # Wait for the session to thaw before sending a screen request.
        if state.stdout.strip() != 'running':
            return None
        result = subprocess.run(
            ['gdbus', 'call', '--session', '--dest', 'org.gnome.ScreenSaver',
             '--object-path', '/org/gnome/ScreenSaver', '--method',
             'org.gnome.ScreenSaver.' + method, *args],
            capture_output=True, text=True, timeout=1, check=True)
    except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
        return None
    return result.stdout.strip()


def wake():
    active = screen('GetActive')
    if active is None:
        return False
    if active == '(true,)':
        if screen('SetActive', 'false') is None:
            return False
        print('The power key requested screen wake.', flush=True)
    return True


fd = os.open(devices[0], os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
pending_wake = False
deadline = None
try:
    while True:
        delay = 0.5 if deadline is None else max(0, min(0.5, deadline - time.monotonic()))
        readable, _, _ = select.select([fd], [], [], delay)
        if readable:
            data = os.read(fd, event_format.size * 64)
            if not data or len(data) % event_format.size:
                raise RuntimeError('The power-key input stream is incomplete.')
            for _, _, event_type, code, value in event_format.iter_unpack(data):
                if event_type != 1 or code != 116:
                    continue
                if value == 1:
                    deadline = None
                    pending_wake = screen('GetActive') in ('(true,)', None)
                    if pending_wake and not wake():
                        deadline = time.monotonic() + 0.25
                elif value == 0 and pending_wake:
                    # Phosh also handles release. Check after its state update.
                    deadline = time.monotonic() + 0.25
        if deadline is not None and time.monotonic() >= deadline:
            if wake():
                deadline = None
                pending_wake = False
            else:
                deadline = time.monotonic() + 0.25
finally:
    os.close(fd)
