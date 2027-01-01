#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check packaged audio defaults and saved user settings without hardware."""
import importlib.util
import json
import socket
import subprocess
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


    def test_session_requires_real_audio_and_bus_sockets(self):
        sockets = []
        self.addCleanup(lambda: [sock.close() for sock in sockets])
        with patch.object(audio.session, 'environment', return_value={
                'XDG_RUNTIME_DIR': str(self.root)}):
            self.assertFalse(audio.session_ready())
            for name in ('bus', 'pipewire-0'):
                sock = socket.socket(socket.AF_UNIX)
                sock.bind(str(self.root / name))
                sockets.append(sock)
            self.assertTrue(audio.session_ready())
            (self.root / 'pipewire-0').unlink()
            (self.root / 'pipewire-0').touch()
            self.assertFalse(audio.session_ready())

    def test_missing_session_starts_no_audio_commands_and_limits_logs(self):
        delays = []
        def sleep(delay):
            delays.append(delay)
            if len(delays) == 8:
                raise KeyboardInterrupt
        with patch.object(audio, 'session_ready', return_value=False), \
                patch.object(audio, 'command') as command, \
                patch.object(audio, 'save') as save, \
                patch.object(audio.time, 'sleep', side_effect=sleep), \
                patch('builtins.print') as output:
            with self.assertRaises(KeyboardInterrupt):
                audio.watch()
        command.assert_not_called()
        save.assert_not_called()
        self.assertEqual(delays, [1, 2, 4, 8, 16, 30, 30, 30])
        self.assertEqual(output.call_count, 1)

    def test_audio_error_backoff_resets_when_session_recovers(self):
        error = subprocess.CalledProcessError(1, ['pw-dump'])
        with patch.object(audio, 'session_ready', return_value=True), \
                patch.object(audio, 'save', side_effect=[error, error, None, error]), \
                patch.object(audio.time, 'sleep', side_effect=[None, None, None, KeyboardInterrupt]) as sleep, \
                patch('builtins.print') as output:
            with self.assertRaises(KeyboardInterrupt):
                audio.watch()
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [1, 2, 1, 1])
        self.assertEqual(output.call_count, 3)

    def test_call_end_restores_media_without_error_backoff(self):
        with patch.object(audio, 'session_ready', return_value=True), \
                patch.object(audio, 'save', side_effect=audio.CallActive), \
                patch.object(audio, 'nodes'), \
                patch.object(audio, 'restore') as restore, \
                patch.object(audio.time, 'sleep', side_effect=[None, KeyboardInterrupt]) as sleep:
            with self.assertRaises(KeyboardInterrupt):
                audio.watch()
        restore.assert_called_once_with()
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [1, 1])

    def test_command_captures_failed_process_stderr(self):
        with patch.object(audio.session, 'user_command', return_value=['pw-dump']), \
                patch.object(audio.subprocess, 'check_output', return_value='{}') as command:
            audio.command('pw-dump')
        self.assertEqual(command.call_args.kwargs['stderr'], subprocess.PIPE)


if __name__ == '__main__':
    unittest.main()
