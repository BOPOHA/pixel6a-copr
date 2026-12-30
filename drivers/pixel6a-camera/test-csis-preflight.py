#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check that every required service must be active."""
import importlib.util
from pathlib import Path
import subprocess
from unittest.mock import patch

root = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('csis_test', root / 'csis-test.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

for failed in (None, *module.UNITS):
    checked = []

    def run(*command):
        assert command[:3] == ('systemctl', 'is-active', '--quiet')
        assert len(command) == 4
        checked.append(command[3])
        if command[3] == failed:
            raise subprocess.CalledProcessError(3, command)
        return ''

    with patch.object(module, 'run', run):
        try:
            module.check_units()
        except subprocess.CalledProcessError:
            assert failed is not None and checked[-1] == failed
        else:
            assert failed is None and checked == list(module.UNITS)

print('Five CSI service preflight cases passed.')
