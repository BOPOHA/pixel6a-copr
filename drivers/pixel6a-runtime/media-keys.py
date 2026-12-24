#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Adjust the default audio output from the physical volume keys."""
from pathlib import Path
import os
import select
import struct
import subprocess
import time

from importlib.util import module_from_spec, spec_from_file_location

spec = spec_from_file_location('pixel_audio_state', Path(__file__).with_name('audio-state.py'))
audio = module_from_spec(spec)
spec.loader.exec_module(audio)
assert Path('/.pixel6a-fedora-root').is_file()
assert os.uname().release == '7.3.0-pixel6a.51.fc45.aarch64'
os.environ['XDG_RUNTIME_DIR'] = '/run/user/1000'
event_format = struct.Struct('@llHHi')
assert event_format.size == 24
devices = []
for event in Path('/sys/class/input').glob('event*'):
    if (event / 'device/name').read_text().strip() != 'gpio-keys':
        continue
    words = (event / 'device/capabilities/key').read_text().split()
    keys = sum(int(word, 16) << (64 * index)
               for index, word in enumerate(reversed(words)))
    if keys & (1 << 114) and keys & (1 << 115):
        devices.append(Path('/dev/input') / event.name)
assert len(devices) == 1


def adjust(code):
    if not audio.protected() or audio.TRANSITION.exists():
        return
    target = '@DEFAULT_AUDIO_SINK@'
    step = '5%+' if code == 115 else '5%-'
    audio.command('wpctl', 'set-volume', '--limit', '1.0', target, step)
    if code == 115:
        audio.command('wpctl', 'set-mute', target, '0')
    audio.save()
    print('The volume key changes the default audio output.', flush=True)


fd = os.open(devices[0], os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
last = 0.0
try:
    while True:
        readable, _, _ = select.select([fd], [], [], 1)
        if not readable:
            continue
        data = os.read(fd, event_format.size * 64)
        if not data or len(data) % event_format.size:
            raise RuntimeError('The volume-key input stream is incomplete.')
        for _, _, event_type, code, value in event_format.iter_unpack(data):
            if event_type != 1 or code not in (114, 115) or value not in (1, 2):
                continue
            now = time.monotonic()
            if now - last < 0.15:
                continue
            try:
                adjust(code)
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
                print(str(error), flush=True)
            last = now
finally:
    os.close(fd)
