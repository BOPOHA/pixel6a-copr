#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Restore and save the protected speaker and media-role volume settings."""
from pathlib import Path
import json
import math
import os
import subprocess
import stat
import sys
import time

import session
from audio_config import read_controls

STATE = Path('/var/lib/pixel6a/audio-state.json')
DEFAULTS = Path('/usr/share/pixel6a/audio-defaults.json')
TRANSITION = Path('/run/pixel6a-audio-transition')
CALIBRATION = Path('/run/pixel6a-speaker-calibration-ready')
SPEAKER = 'alsa_output.platform-pixel6a-aoc-card.HiFi__Speaker__sink'
ROLE_PREFIX = 'input.loopback.sink.role.'
ROLES = ('multimedia', 'notification', 'phone', 'alarm', 'ringtone', 'alert')


def command(*args):
    if args[0] in ('pw-dump', 'wpctl') or (args[0] == 'systemctl' and '--user' in args):
        args = session.user_command(*args)
    return subprocess.check_output(args, text=True, timeout=8, stderr=subprocess.PIPE)


def protected():
    return CALIBRATION.is_file() and CALIBRATION.read_text().strip() == 'verified'


class CallActive(RuntimeError):
    pass


def nodes():
    result = {}
    for item in json.loads(command('pw-dump')):
        info = item.get('info', {})
        props = info.get('props', {})
        name = props.get('node.name', '')
        if name.startswith('alsa_output.platform-pixel6a-aoc-card.') and any(
                marker in name for marker in ('Voice Call__', 'Voice_Call__')):
            raise CallActive('The call audio profile is active.')
        if props.get('media.class') != 'Audio/Sink':
            continue
        if name != SPEAKER and name not in {ROLE_PREFIX + role for role in ROLES}:
            continue
        for parameters in info.get('params', {}).get('Props', []):
            channels = parameters.get('channelVolumes')
            if channels:
                volume = min(1, max(0, max(channels) ** (1 / 3)))
                result[name] = {'id': item['id'], 'volume': round(volume, 4),
                                'mute': bool(parameters.get('mute', False))}
                break
    if SPEAKER not in result or ROLE_PREFIX + 'multimedia' not in result:
        raise RuntimeError('The speaker and multimedia nodes must be available.')
    return result


def valid_setting(setting):
    volume = setting.get('volume')
    return (type(volume) in (float, int) and math.isfinite(volume)
            and 0 <= volume <= 1 and type(setting.get('mute')) is bool)


def read_settings(path):
    data = json.loads(path.read_text())
    if (not isinstance(data, dict) or data.get('version') != 1
            or not isinstance(data.get('nodes'), dict)):
        raise ValueError('The audio state is invalid.')
    for name, setting in data['nodes'].items():
        if name != SPEAKER and name not in {ROLE_PREFIX + role for role in ROLES}:
            raise ValueError('The audio node is unsupported.')
        if not isinstance(setting, dict) or not valid_setting(setting):
            raise ValueError('The audio volume or mute setting is invalid.')
    return data['nodes']


def load():
    settings = read_settings(DEFAULTS)
    managed = {SPEAKER} | {ROLE_PREFIX + role for role in ROLES}
    if settings.keys() != managed:
        raise ValueError('The default audio state must contain all managed nodes.')
    if STATE.exists():
        settings.update(read_settings(STATE))
    return settings


def save():
    if TRANSITION.exists() or not protected():
        return
    data = {'version': 1, 'nodes': {name: {key: value for key, value in setting.items()
                                          if key != 'id'}
                                   for name, setting in nodes().items()}}
    text = json.dumps(data, sort_keys=True) + '\n'
    STATE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if STATE.exists() and STATE.read_text() == text:
        return
    temporary = STATE.with_suffix('.json.tmp')
    with temporary.open('w') as stream:
        os.chmod(temporary, 0o600)
        stream.write(text)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(STATE)


def restore():
    if not protected():
        raise RuntimeError('Verified speaker calibration is required.')
    saved = load()
    controls = read_controls(DEFAULTS)
    for attempt in range(30):
        try:
            for unit in ('gnome-session-initialized.target', 'mobi.phosh.Shell.service',
                         'org.gnome.SettingsDaemon.MediaKeys.service'):
                command('systemctl', '--user', 'is-active', '--quiet', unit)
            current = nodes()
            break
        except (RuntimeError, subprocess.SubprocessError):
            if attempt == 29:
                raise
            time.sleep(0.3)
    command('wpctl', 'set-default', str(current[SPEAKER]['id']))
    for setting in current.values():
        command('wpctl', 'set-mute', str(setting['id']), '1')
    for name, setting in current.items():
        target = saved[name]
        command('wpctl', 'set-volume', str(setting['id']), str(target['volume']))
    for prefix in ('', 'R '):
        firmware = command('amixer', '-c0', 'cget', 'name=' + prefix + 'DSP1 Firmware')
        preload = command('amixer', '-c0', 'cget', 'name=' + prefix + 'DSP1 Preload Switch')
        if 'values=9' not in firmware or 'values=on' not in preload:
            raise RuntimeError('Active amplifier protection firmware is required.')
        command('amixer', '-q', '-c0', 'cset', 'name=' + prefix + 'Digital PCM Volume', str(controls['digital_volume']))
        digital = command('amixer', '-c0', 'cget', 'name=' + prefix + 'Digital PCM Volume')
        if f"values={controls['digital_volume']}" not in digital:
            raise RuntimeError('The protected amplifier volume is incorrect.')
        command('amixer', '-q', '-c0', 'cset', 'name=' + prefix + 'PCM Source', 'DSP')
    for control, value in (('PCM Playback Volume', str(controls['playback_volume'])),
                           ('TDM_0_RX Mixer EP2', '1'),
                           ('PCM Playback Switch', '1'),
                           ('AMP PCM Gain', str(controls['amp_gain'])),
                           ('R AMP PCM Gain', str(controls['amp_gain'])),
                           ('Main AMP Enable Switch', '1'),
                           ('R Main AMP Enable Switch', '1')):
        command('amixer', '-q', '-c0', 'cset', 'name=' + control, value)
    for name, setting in current.items():
        target = saved[name]
        command('wpctl', 'set-mute', str(setting['id']), '1' if target['mute'] else '0')
    TRANSITION.unlink(missing_ok=True)
    save()
    print('The protected audio settings are restored.', flush=True)


def session_ready():
    runtime = Path(session.environment()['XDG_RUNTIME_DIR'])
    for name in ('bus', 'pipewire-0'):
        try:
            if not stat.S_ISSOCK((runtime / name).stat().st_mode):
                return False
        except FileNotFoundError:
            return False
    return True


def watch():
    call_active = False
    delay = 1
    last_error = None
    while True:
        try:
            if not session_ready():
                raise RuntimeError('The desktop audio session is unavailable.')
            if call_active:
                nodes()
                restore()
                call_active = False
            else:
                save()
        except CallActive:
            call_active = True
            delay = 1
            last_error = None
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            message = str(error)
            if message != last_error:
                print(message, flush=True)
                last_error = message
            time.sleep(delay)
            delay = min(30, delay * 2)
            continue
        else:
            if last_error is not None:
                print('The desktop audio session is available.', flush=True)
            last_error = None
            delay = 1
        time.sleep(1)


def main():
    if not Path('/.pixel6a-fedora-root').is_file() or os.geteuid() != 0:
        raise SystemExit('Use the protected Fedora hardware service.')
    os.environ.update(session.environment())
    action = sys.argv[1]
    if action == 'restore':
        restore()
    elif action == 'save':
        save()
    elif action == 'watch':
        watch()
    else:
        raise SystemExit('Use restore, save, or watch.')


if __name__ == '__main__':
    main()
