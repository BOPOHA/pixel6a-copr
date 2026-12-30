#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check camera startup guards and removal without hardware."""
import ast
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

root = Path(__file__).parent
source = ast.parse(root.joinpath('camera-setup.py').read_text())
source.body = [node for node in source.body if not (
    isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id in ('camera', 'csis') for target in node.targets))]
namespace = {'__name__': 'camera_setup_test'}
exec(compile(source, str(root / 'camera-setup.py'), 'exec'), namespace)
setup = SimpleNamespace(**namespace)

with tempfile.TemporaryDirectory(prefix='pixel6a-camera-unit-') as work:
    base = Path(work)
    setup.STATE = base / 'state.json'
    setup.PARAMS = base / 'sys/module/pixel6a_camera_pmic/parameters'
    csis_params = base / 'sys/module/pixel6a_csis_node/parameters'
    calls = []
    def mapped(*parts):
        value = Path(*parts)
        return base / str(value).lstrip('/') if str(value).startswith('/sys/module') else value
    def fail_units():
        raise RuntimeError('A protection service is inactive.')
    def unused_prepare(name):
        raise AssertionError('Startup must stop before pin access.')
    def run(*args):
        calls.append(args)
        return ''
    def remove(name):
        calls.append(('remove', name))
    camera = SimpleNamespace(MODULE='pixel6a_camera_pmic', prepare=unused_prepare,
                             check_restored=lambda state: calls.append(('restored',)))
    csis = SimpleNamespace(PARAMS=csis_params, run=run, check_units=lambda: None,
                           read=lambda name: csis_params.joinpath(name).read_text())
    namespace.update(STATE=setup.STATE, PARAMS=setup.PARAMS, camera=camera, csis=csis,
                     Path=mapped, remove_module=remove)
    def rejected(function, text):
        try:
            function()
        except RuntimeError as error:
            assert text in str(error), str(error)
        else:
            raise AssertionError('The unsafe operation was accepted.')
    setup.stop()
    assert not calls
    setup.PARAMS.mkdir(parents=True)
    rejected(setup.stop, 'record is absent')
    assert not calls
    setup.STATE.write_text('{}')
    setup.PARAMS.joinpath('startup').write_text('N')
    rejected(setup.stop, 'manual camera')
    assert not calls
    setup.PARAMS.joinpath('startup').write_text('Y')
    setup.PARAMS.joinpath('startup_active').write_text('Y')
    original_write = Path.write_text
    def failed_write(path, value, *args, **kwargs):
        if path == setup.PARAMS / 'detach':
            raise OSError('Detach failed.')
        return original_write(path, value, *args, **kwargs)
    with patch.object(Path, 'write_text', failed_write):
        try:
            setup.stop()
        except OSError:
            pass
        else:
            raise AssertionError('Failed detach was accepted.')
    assert not calls and setup.STATE.exists()
    csis_params.mkdir(parents=True)
    for name, value in (('restored','Y'),('context_match','Y'),('after_status','1'),('test_error','0')):
        csis_params.joinpath(name).write_text(value)
    (base / 'sys/module/gs101_csis').mkdir()
    def complete_write(path, value, *args, **kwargs):
        if path == setup.PARAMS / 'detach':
            setup.PARAMS.joinpath('startup_active').write_text('N')
            setup.PARAMS.joinpath('restored').write_text('Y')
        return original_write(path, value, *args, **kwargs)
    with patch.object(Path, 'write_text', complete_write):
        setup.stop()
    assert calls == [('remove','pixel6a_camera_pmic'),('remove','gs101_csis'),('remove','pixel6a_csis_node'),('restored',)]
    assert not setup.STATE.exists()
    calls.clear()
    setup.PARAMS.joinpath('startup_active').write_text('Y')
    setup.start()
    assert not calls
    setup.PARAMS.joinpath('startup_active').write_text('N')
    csis.check_units = fail_units
    rejected(setup.start, 'protection service')
    assert not setup.STATE.exists()
    csis.check_units = lambda: None
    rejected(setup.start, 'already loaded')
    assert not setup.STATE.exists()
    print('Eight camera startup guard and removal cases pass.')

unit = root.joinpath('pixel6a-camera-setup.service').read_text().splitlines()
def dependencies(key):
    return {value for line in unit if line.startswith(key + '=')
            for value in line.split('=', 1)[1].split()}
required = dependencies('Requires')
assert 'pixel6a-battery-setup.service' in required
assert 'pixel6a-battery-setup.service' in dependencies('After')
assert 'pixel6a-charge-policy.timer' in dependencies('Wants')
assert 'pixel6a-charge-policy.timer' not in required
assert 'pixel6a-charge-policy.timer' in dependencies('After')
assert {'pixel6a-cpu-guard.service', 'pixel6a-audio-ready.service',
        'pixel6a-camera-gpio-setup.service', 'sshd.service'} <= required
print('Camera startup waits for battery setup and checks the active charge timer.')
