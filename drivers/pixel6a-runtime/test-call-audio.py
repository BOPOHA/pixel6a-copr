#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check native call endpoint validation and PCM handle cleanup."""
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import Mock

spec = importlib.util.spec_from_file_location("call_audio", Path(__file__).with_name("call-audio.py"))
audio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audio)


class CallAudioTests(unittest.TestCase):
    def test_volume_and_mute(self):
        self.assertEqual(audio.volume("Volume: 0.37"), (37, False))
        self.assertEqual(audio.volume("Volume: 1.20 [MUTED]"), (100, True))
        with self.assertRaises(ValueError):
            audio.volume("invalid")

    def test_select_call_nodes_and_ignore_media(self):
        def node(number, kind, name):
            return {"id": number, "info": {"props": {
                "media.class": kind, "node.name": name}}}
        nodes = [node(1, "Audio/Sink", "media"),
                 node(2, "Audio/Sink", "alsa_output.platform-pixel6a-aoc-card.Voice_Call__Earpiece__sink"),
                 node(3, "Audio/Source", "alsa_input.platform-pixel6a-aoc-card.Voice_Call__Mic__source")]
        self.assertEqual(audio.call_nodes(json.dumps(nodes)), ("2", "3"))
        with self.assertRaises(RuntimeError):
            audio.call_nodes(json.dumps(nodes[:2]))
        with self.assertRaises(RuntimeError):
            audio.call_nodes(json.dumps(nodes + [nodes[1]]))

    def test_reject_media_endpoints(self):
        with self.assertRaises(RuntimeError):
            audio.check_card("00-02: EP1 capture\n00-03: EP2 playback")
        audio.check_card("00-04: EP5 call playback\n00-05: EP4 call capture")

    def test_prepare_starts_native_call_path(self):
        alsa = Mock()
        def open_handle(pointer, *_args):
            pointer._obj.value = 1
            return 0
        alsa.snd_pcm_open.side_effect = open_handle
        alsa.snd_pcm_set_params.return_value = 0
        alsa.snd_pcm_prepare.return_value = 0
        handle = audio.PCM(alsa, b"hw:Pixel6aAOC,4", 0)
        alsa.snd_pcm_prepare.assert_called_once()
        handle.close()
        handle.close()
        alsa.snd_pcm_close.assert_called_once()

    def test_close_failed_prepare(self):
        alsa = Mock()
        def open_handle(pointer, *_args):
            pointer._obj.value = 1
            return 0
        alsa.snd_pcm_open.side_effect = open_handle
        alsa.snd_pcm_set_params.return_value = -22
        alsa.snd_strerror.return_value = b"Invalid argument"
        with self.assertRaises(RuntimeError):
            audio.PCM(alsa, b"hw:Pixel6aAOC,4", 0)
        alsa.snd_pcm_close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
