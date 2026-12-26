#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check session settings without a device or a local desktop account."""
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import session


class SessionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='pixel6a-session-')
        self.addCleanup(temporary.cleanup)
        self.config = Path(temporary.name) / 'session.conf'
        self.config.write_text('[Session]\nUser=owner\nUID=1234\n')

    def test_packaged_identity(self):
        self.assertEqual(session.identity(Path(__file__).with_name('session.conf')), ('pixel6a', 1000))

    def test_custom_environment_and_command(self):
        with patch.object(session.pwd, 'getpwnam', return_value=SimpleNamespace(pw_uid=1234)), \
                patch.object(session.os, 'geteuid', return_value=0):
            command = session.user_command('wpctl', 'status', path=self.config)
        self.assertEqual(command[:5], ['runuser', '-u', 'owner', '--', 'env'])
        self.assertIn('XDG_RUNTIME_DIR=/run/user/1234', command)
        self.assertIn('DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1234/bus', command)
        self.assertEqual(command[-2:], ['wpctl', 'status'])

    def test_account_uid_must_match(self):
        with patch.object(session.pwd, 'getpwnam', return_value=SimpleNamespace(pw_uid=1000)):
            with self.assertRaises(ValueError):
                session.user_command('true', path=self.config)

    def test_session_user_does_not_need_runuser(self):
        with patch.object(session.pwd, 'getpwnam', return_value=SimpleNamespace(pw_uid=1234)), \
                patch.object(session.os, 'geteuid', return_value=1234):
            self.assertEqual(session.user_command('true', path=self.config)[0], 'env')

    def test_other_user_is_rejected(self):
        with patch.object(session.pwd, 'getpwnam', return_value=SimpleNamespace(pw_uid=1234)), \
                patch.object(session.os, 'geteuid', return_value=2000):
            with self.assertRaises(ValueError):
                session.user_command('true', path=self.config)

    def test_invalid_identity_is_rejected(self):
        for user, uid in (('root', '1000'), ('owner;id', '1234'), ('owner', '0'),
                          ('owner', '65536'), ('owner', '-1'), ('owner', 'bad')):
            with self.subTest(user=user, uid=uid):
                self.config.write_text(f'[Session]\nUser={user}\nUID={uid}\n')
                with self.assertRaises(ValueError):
                    session.identity(self.config)

    def test_builder_reads_identity_before_account_creation(self):
        result = subprocess.run([sys.executable, str(Path(session.__file__)),
                                 '--config', str(self.config), 'identity'],
                                check=True, capture_output=True, text=True)
        self.assertEqual(result.stdout.strip(), 'owner 1234')


if __name__ == '__main__':
    unittest.main()
