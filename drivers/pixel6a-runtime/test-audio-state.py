#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check packaged audio defaults and saved user settings without hardware."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('audio_state', Path(__file__).with_name('audio-state.py'))
audio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audio)


class AudioStateTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='pixel6a-audio-state-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.defaults = self.root / 'defaults.json'
        self.defaults.write_bytes(Path(__file__).with_name('audio-defaults.json').read_bytes())
        self.state = self.root / 'state.json'
        for name, value in (('DEFAULTS', self.defaults), ('STATE', self.state)):
            context = patch.object(audio, name, value)
            context.start()
            self.addCleanup(context.stop)

    def test_packaged_defaults_enable_protected_ringtone_output(self):
        settings = audio.load()
        self.assertEqual(set(settings), {audio.SPEAKER} | {audio.ROLE_PREFIX + role for role in audio.ROLES})
        self.assertFalse(settings[audio.SPEAKER]['mute'])
        self.assertFalse(settings[audio.ROLE_PREFIX + 'ringtone']['mute'])
        self.assertTrue(all(settings[audio.ROLE_PREFIX + role]['mute']
                            for role in audio.ROLES if role != 'ringtone'))
        self.assertEqual(settings[audio.SPEAKER]['volume'], 0.35)
        self.assertTrue(all(settings[audio.ROLE_PREFIX + role]['volume'] == 1 for role in audio.ROLES))

    def test_partial_saved_state_uses_defaults_for_other_nodes(self):
        speaker = {'volume': 0.5, 'mute': False}
        self.state.write_text(json.dumps({'version': 1, 'nodes': {audio.SPEAKER: speaker}}))
        settings = audio.load()
        self.assertEqual(settings[audio.SPEAKER], speaker)
        self.assertFalse(settings[audio.ROLE_PREFIX + 'ringtone']['mute'])
        self.assertTrue(all(settings[audio.ROLE_PREFIX + role]['mute']
                            for role in audio.ROLES if role != 'ringtone'))

    def test_missing_and_incomplete_defaults_fail(self):
        self.defaults.unlink()
        with self.assertRaises(FileNotFoundError):
            audio.load()
        self.defaults.write_text(json.dumps({'version': 1, 'nodes': {}}))
        with self.assertRaisesRegex(ValueError, 'all managed nodes'):
            audio.load()

    def test_invalid_saved_state_fails(self):
        for volume in (-1, 2, float('nan'), float('inf'), True):
            with self.subTest(volume=volume):
                self.state.write_text(json.dumps({'version': 1, 'nodes': {
                    audio.SPEAKER: {'volume': volume, 'mute': False}}}))
                with self.assertRaises(ValueError):
                    audio.load()
        self.state.write_text(json.dumps({'version': 1, 'nodes': {
            'other-output': {'volume': 0.5, 'mute': False}}}))
        with self.assertRaisesRegex(ValueError, 'unsupported'):
            audio.load()


    def test_call_profile_keeps_saved_media_state(self):
        original = json.dumps({'version': 1, 'nodes': {
            audio.SPEAKER: {'volume': 0.7, 'mute': False}}})
        self.state.write_text(original)
        call_nodes = [{'info': {'props': {
            'media.class': 'Audio/Sink',
            'node.name': 'alsa_output.platform-pixel6a-aoc-card.Voice_Call__Earpiece__sink'}}}]
        with patch.object(audio, 'protected', return_value=True), \
                patch.object(audio, 'TRANSITION', self.root / 'transition'), \
                patch.object(audio, 'command', return_value=json.dumps(call_nodes)):
            with self.assertRaises(audio.CallActive):
                audio.save()
        self.assertEqual(self.state.read_text(), original)

    def test_restore_uses_common_controls_after_protection_checks(self):
        data = json.loads(self.defaults.read_text())
        controls = {'playback_volume': 900, 'amp_gain': 16, 'digital_volume': 800}
        data['speaker_controls'] = controls
        self.defaults.write_text(json.dumps(data))
        current = {name: dict(value, id=index) for index, (name, value) in
                   enumerate(audio.load().items(), 1)}

        def command(*args):
            if args[0] == 'amixer' and 'cget' in args:
                if args[-1].endswith('DSP1 Firmware'):
                    return 'values=9'
                if args[-1].endswith('DSP1 Preload Switch'):
                    return 'values=on'
                return 'values=800'
            return ''

        with patch.object(audio, 'protected', return_value=True), \
                patch.object(audio, 'nodes', return_value=current), \
                patch.object(audio, 'command', side_effect=command) as commands, \
                patch.object(audio, 'TRANSITION', self.root / 'transition'), \
                patch.object(audio, 'save'):
            audio.restore()
        calls = [item.args for item in commands.call_args_list]
        for prefix in ('', 'R '):
            for control, value in (('Digital PCM Volume', '800'), ('AMP PCM Gain', '16')):
                self.assertIn(('amixer', '-q', '-c0', 'cset', 'name=' + prefix + control, value), calls)
        self.assertIn(('amixer', '-q', '-c0', 'cset', 'name=PCM Playback Volume', '900'), calls)

    def test_restore_requires_calibration_before_hardware_commands(self):
        with patch.object(audio, 'protected', return_value=False), \
                patch.object(audio, 'command') as command:
            with self.assertRaisesRegex(RuntimeError, 'calibration'):
                audio.restore()
        command.assert_not_called()

    def test_restore_rejects_invalid_controls_before_hardware_commands(self):
        data = json.loads(self.defaults.read_text())
        data['speaker_controls']['amp_gain'] = 18
        self.defaults.write_text(json.dumps(data))
        with patch.object(audio, 'protected', return_value=True), \
                patch.object(audio, 'command') as command:
            with self.assertRaises(ValueError):
                audio.restore()
        command.assert_not_called()


if __name__ == '__main__':
    unittest.main()
