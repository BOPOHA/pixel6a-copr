#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check the common speaker values and generated ALSA profile."""
import json
from pathlib import Path
import tempfile
import unittest

import audio_config


class AudioConfigTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='pixel6a-audio-config-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.defaults = self.root / 'defaults.json'
        self.defaults.write_bytes(Path(__file__).with_name('audio-defaults.json').read_bytes())
        self.template = Path(__file__).with_name('HiFi.conf.in')
        self.profile = self.root / 'HiFi.conf'

    def test_profile_uses_common_values_for_both_amplifiers(self):
        audio_config.generate_profile(self.template, self.defaults, self.profile)
        text = self.profile.read_text()
        controls = audio_config.read_controls(self.defaults)
        self.assertIn(f"name='PCM Playback Volume' {controls['playback_volume']}", text)
        for prefix in ('', 'R '):
            self.assertIn(f"name='{prefix}AMP PCM Gain' {controls['amp_gain']}", text)
            self.assertIn(f"name='{prefix}Digital PCM Volume' {controls['digital_volume']}", text)
        self.assertNotIn('@AMP_GAIN@', text)

    def test_invalid_control_is_rejected(self):
        original = json.loads(self.defaults.read_text())
        for name, maximum in audio_config.LIMITS.items():
            for value in (-1, maximum + 1, True, '17'):
                with self.subTest(name=name, value=value):
                    data = json.loads(json.dumps(original))
                    data['speaker_controls'][name] = value
                    self.defaults.write_text(json.dumps(data))
                    with self.assertRaises(ValueError):
                        audio_config.read_controls(self.defaults)

    def test_missing_controls_are_rejected(self):
        self.defaults.write_text('{}')
        with self.assertRaises(ValueError):
            audio_config.read_controls(self.defaults)

    def test_unknown_profile_setting_is_rejected(self):
        template = self.root / 'template'
        template.write_text(self.template.read_text() + '@UNKNOWN@\n')
        with self.assertRaises(ValueError):
            audio_config.generate_profile(template, self.defaults, self.profile)
        self.assertFalse(self.profile.exists())


if __name__ == '__main__':
    unittest.main()
