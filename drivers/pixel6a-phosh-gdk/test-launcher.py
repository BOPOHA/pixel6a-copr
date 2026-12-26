#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check the Phosh launcher without loading a GTK library."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TEMPLATE = Path(sys.argv.pop(1))
KERNEL = sys.argv.pop(1)
GTK = sys.argv.pop(1)


class LauncherTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='pixel6a-phosh-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        self.libdir = self.root / 'library'
        self.libdir.mkdir()
        self.library = self.libdir / 'libgdk-3.so.0'
        self.library.write_text('test library')
        self.stub('rpm', '#!/bin/sh\nprintf "%s" "$TEST_GTK"\n')
        self.stub('uname', '#!/bin/sh\nprintf "%s" "$TEST_KERNEL"\n')
        self.stub('phosh', f'#!{sys.executable}\nimport json, os, sys\n'
                  'print(json.dumps({"args": sys.argv[1:], "library": os.environ["LD_LIBRARY_PATH"]}))\n')
        text = TEMPLATE.read_text()
        for name, value in {'GDK_LIBDIR': self.libdir, 'KERNEL_RELEASE': KERNEL,
                            'GTK_RELEASE': GTK, 'PHOSH_BIN': self.bin / 'phosh'}.items():
            text = text.replace('@' + name + '@', str(value))
        self.launcher = self.root / 'launcher'
        self.launcher.write_text(text)
        self.environment = dict(os.environ, PATH=str(self.bin) + ':' + os.environ['PATH'],
                                TEST_KERNEL=KERNEL, TEST_GTK=GTK, LD_LIBRARY_PATH='/existing')

    def stub(self, name, text):
        path = self.bin / name
        path.write_text(text)
        path.chmod(0o755)

    def run_launcher(self):
        return subprocess.run(['bash', str(self.launcher), '--unlocked', 'two words'],
                              env=self.environment, text=True, capture_output=True)

    def test_matching_versions_use_private_library_and_keep_arguments(self):
        result = self.run_launcher()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data['args'], ['--unlocked', 'two words'])
        self.assertEqual(data['library'], str(self.libdir) + ':/existing')

    def test_wrong_kernel_stops_before_application_start(self):
        self.environment['TEST_KERNEL'] = 'wrong'
        result = self.run_launcher()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('requires kernel', result.stderr)
        self.assertEqual(result.stdout, '')

    def test_wrong_gtk_stops_before_application_start(self):
        self.environment['TEST_GTK'] = 'wrong'
        result = self.run_launcher()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('requires GTK', result.stderr)
        self.assertEqual(result.stdout, '')

    def test_missing_library_stops_before_application_start(self):
        self.library.unlink()
        result = self.run_launcher()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('library is missing', result.stderr)
        self.assertEqual(result.stdout, '')


if __name__ == '__main__':
    unittest.main()
