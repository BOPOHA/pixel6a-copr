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

    def test_packaged_defaults_keep_all_outputs_muted(self):
        settings = audio.load()
        self.assertEqual(set(settings), {audio.SPEAKER} | {audio.ROLE_PREFIX + role for role in audio.ROLES})
        self.assertTrue(all(item['mute'] for item in settings.values()))
        self.assertEqual(settings[audio.SPEAKER]['volume'], 0.35)
        self.assertTrue(all(settings[audio.ROLE_PREFIX + role]['volume'] == 1 for role in audio.ROLES))

    def test_partial_saved_state_uses_defaults_for_other_nodes(self):
        speaker = {'volume': 0.5, 'mute': False}
        self.state.write_text(json.dumps({'version': 1, 'nodes': {audio.SPEAKER: speaker}}))
        settings = audio.load()
        self.assertEqual(settings[audio.SPEAKER], speaker)
        self.assertTrue(all(settings[audio.ROLE_PREFIX + role]['mute'] for role in audio.ROLES))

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


if __name__ == '__main__':
    unittest.main()
