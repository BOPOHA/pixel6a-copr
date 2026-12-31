#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check GDC startup, module matching, and failed power restoration."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('power_setup',Path(__file__).with_name('power-setup.py'))
setup=importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)

class PowerTests(unittest.TestCase):
    def setUp(self):
        self.work=tempfile.TemporaryDirectory(prefix='pixel6a-power-test-')
        self.base=Path(self.work.name)
        self.params=self.base/'parameters'
        self.params.mkdir()
        self.values(ready='Y',held='Y',status='1',test_error='0')
        self.writes=[]
        self.original=Path.write_text
        self.mode='pass'
    def tearDown(self):
        self.work.cleanup()
    def values(self,**values):
        for name,value in values.items():
            (self.params/name).write_text(value)
    def update(self,path,text,*args,**kwargs):
        if path==self.params/'hold':
            self.writes.append(text)
            if text=='0' and self.mode=='raise':
                raise OSError('Power-off failed.')
            if text=='0':
                values={'held':'N','status':'0','test_error':'0'}
                if self.mode=='status':values['status']='1'
                if self.mode=='error':values['test_error']='-5'
            else:
                values={'held':'Y','status':'1','test_error':'0'}
            for name,value in values.items():
                self.original(self.params/name,value)
            return len(text)
        return self.original(path,text,*args,**kwargs)
    def test_idle_request(self):
        with patch.object(Path,'write_text',lambda path,text,*args,**kwargs:self.update(path,text,*args,**kwargs)):setup.set_idle(self.params)
        self.assertEqual(self.writes,['0'])
        self.assertEqual(setup.state(self.params)['status'],'0')
    def test_idempotent_off(self):
        self.values(held='N',status='0')
        with patch.object(Path,'write_text',lambda path,text,*args,**kwargs:self.update(path,text,*args,**kwargs)):setup.set_idle(self.params)
        self.assertEqual(self.writes,[])
    def test_not_ready(self):
        self.values(ready='N')
        with self.assertRaisesRegex(RuntimeError,'not ready'):setup.set_idle(self.params)
        self.assertEqual(self.writes,[])
    def test_provider_error(self):
        self.values(test_error='-5')
        with self.assertRaisesRegex(RuntimeError,'not ready'):setup.set_idle(self.params)
        self.assertEqual(self.writes,[])
    def test_invalid_state(self):
        self.values(held='N',status='1')
        with self.assertRaisesRegex(RuntimeError,'invalid'):setup.set_idle(self.params)
        self.assertEqual(self.writes,[])
    def test_failed_status_restores(self):
        self.mode='status'
        with patch.object(Path,'write_text',lambda path,text,*args,**kwargs:self.update(path,text,*args,**kwargs)),self.assertRaises(RuntimeError):setup.set_idle(self.params)
        self.assertEqual(self.writes,['0','1'])
        self.assertEqual(setup.state(self.params)['status'],'1')
    def test_power_error_restores(self):
        self.mode='error'
        with patch.object(Path,'write_text',lambda path,text,*args,**kwargs:self.update(path,text,*args,**kwargs)),self.assertRaises(RuntimeError):setup.set_idle(self.params)
        self.assertEqual(self.writes,['0','1'])
    def test_write_failure_restores(self):
        self.mode='raise'
        with patch.object(Path,'write_text',lambda path,text,*args,**kwargs:self.update(path,text,*args,**kwargs)),self.assertRaises(OSError):setup.set_idle(self.params)
        self.assertEqual(self.writes,['0','1'])
    def test_module_matches(self):
        module=self.base/'driver.ko';module.write_bytes(b'ELF GNU-NOTE data')
        setup.verify_module({'build_note':lambda notes:notes},module,b'GNU-NOTE')
    def test_wrong_module_rejected(self):
        module=self.base/'driver.ko';module.write_bytes(b'ELF different image')
        with self.assertRaisesRegex(RuntimeError,'differs'):setup.verify_module({'build_note':lambda notes:notes},module,b'GNU-NOTE')

if __name__=='__main__':unittest.main()
