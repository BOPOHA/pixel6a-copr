#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check the Video Player launcher without starting an application."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TEMPLATE = Path(sys.argv.pop(1))
VERSION = sys.argv.pop(1)


class LauncherTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='pixel6a-showtime-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        self.plugin = self.root / 'plugin'
        self.plugin.mkdir()
        self.library = self.plugin / 'libgstvideo4linux2.so'
        self.library.write_text('test plugin')
        self.stub('rpm', '#!/bin/sh\nprintf "%s" "$TEST_VERSION"\n')
        self.stub('showtime', f'#!{sys.executable}\nimport json, os, sys\n'
                  'print(json.dumps({"args": sys.argv[1:], "registry": os.environ["GST_REGISTRY"], '
                  '"plugins": os.environ["GST_PLUGIN_PATH_1_0"]}))\n')
        text = TEMPLATE.read_text()
        for name, value in {'PLUGIN_DIR': self.plugin, 'GSTREAMER_VERSION': VERSION,
                            'SHOWTIME_BIN': self.bin / 'showtime'}.items():
            text = text.replace('@' + name + '@', str(value))
        self.launcher = self.root / 'launcher'
        self.launcher.write_text(text)
        self.environment = dict(os.environ, PATH=str(self.bin) + ':' + os.environ['PATH'],
                                TEST_VERSION=VERSION, XDG_CACHE_HOME=str(self.root / 'cache'),
                                GST_PLUGIN_PATH_1_0='/existing')

    def stub(self, name, text):
        path = self.bin / name
        path.write_text(text)
        path.chmod(0o755)

    def run_launcher(self):
        return subprocess.run(['bash', str(self.launcher), 'movie name.mp4', '--flag'],
                              env=self.environment, text=True, capture_output=True)

    def test_matching_version_uses_private_plugin_and_keeps_arguments(self):
        result = self.run_launcher()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data['args'], ['movie name.mp4', '--flag'])
        self.assertEqual(data['plugins'], str(self.plugin) + ':/existing')
        self.assertEqual(data['registry'], str(self.root / 'cache' / 'gstreamer-1.0' /
                                              f'pixel6a-showtime-{VERSION}.bin'))

    def test_incompatible_version_stops_before_application_start(self):
        self.environment['TEST_VERSION'] = '0.0.0'
        result = self.run_launcher()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('requires GStreamer', result.stderr)
        self.assertEqual(result.stdout, '')

    def test_missing_plugin_stops_before_application_start(self):
        self.library.unlink()
        result = self.run_launcher()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('plugin is missing', result.stderr)
        self.assertEqual(result.stdout, '')


if __name__ == '__main__':
    unittest.main()
