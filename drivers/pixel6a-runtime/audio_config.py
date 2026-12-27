#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Use one source for the protected speaker control values."""
import json
from pathlib import Path
import re
import sys

EARPIECE_GAIN = 6
DEFAULTS = Path('/usr/share/pixel6a/audio-defaults.json')
LIMITS = {'playback_volume': 1000, 'amp_gain': 17, 'digital_volume': 817}


def read_controls(path=DEFAULTS):
    controls = json.loads(Path(path).read_text()).get('speaker_controls')
    if not isinstance(controls, dict) or controls.keys() != LIMITS.keys():
        raise ValueError('The default speaker controls are missing or invalid.')
    for name, maximum in LIMITS.items():
        value = controls[name]
        if type(value) is not int or not 0 <= value <= maximum:
            raise ValueError(f'The speaker control {name} is outside its tested range.')
    return controls


def generate_profile(template, defaults, output):
    text = Path(template).read_text()
    for name, value in read_controls(defaults).items():
        token = f'@{name.upper()}@'
        if token not in text:
            raise ValueError(f'The audio profile has no {token} setting.')
        text = text.replace(token, str(value))
    text = text.replace('@EARPIECE_GAIN@', str(EARPIECE_GAIN))
    if re.search(r'@[A-Z_]+@', text):
        raise ValueError('The audio profile contains an unknown setting.')
    Path(output).write_text(text)


if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit('Usage: audio_config.py TEMPLATE DEFAULTS OUTPUT')
    generate_profile(*sys.argv[1:])
