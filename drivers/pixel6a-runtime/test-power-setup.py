#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check domain startup, module matching, and failed power restoration."""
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
        self.other=None
        self.other_mode='pass'
        self.events=[]
    def tearDown(self):
        self.work.cleanup()
    def values(self,**values):
        for name,value in values.items():
            (self.params/name).write_text(value)
    def update(self,path,text,*args,**kwargs):
        if path==self.params/'hold' or self.other is not None and path==self.other/'hold':
            self.writes.append(text)
            self.events.append((path.parent.name,text))
            mode=self.mode if path.parent==self.params else self.other_mode
            if text=='0' and mode=='raise':
                raise OSError('Power-off failed.')
            if text=='0':
                values={'held':'N','status':'0','test_error':'0'}
                if mode=='status':values['status']='1'
                if mode=='error':values['test_error']='-5'
            else:
                values={'held':'Y','status':'1','test_error':'0'}
            for name,value in values.items():
                self.original(path.parent/name,value)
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

    def second_domain(self):
        self.other=self.base/'other'
        self.other.mkdir()
        for name,value in {'ready':'Y','held':'Y','status':'1','test_error':'0'}.items():
            (self.other/name).write_text(value)
    def test_two_domains_idle(self):
        self.second_domain()
        with patch.object(Path,'write_text',lambda path,text,*args,**kwargs:self.update(path,text,*args,**kwargs)):
            setup.set_domains_idle([self.params,self.other])
        self.assertEqual(self.events,[('parameters','0'),('other','0')])
        self.assertEqual(setup.state(self.params)['status'],'0')
        self.assertEqual(setup.state(self.other)['status'],'0')
    def test_second_failure_restores_first(self):
        self.second_domain();self.other_mode='status'
        with patch.object(Path,'write_text',lambda path,text,*args,**kwargs:self.update(path,text,*args,**kwargs)),self.assertRaises(RuntimeError):
            setup.set_domains_idle([self.params,self.other])
        self.assertEqual(self.events,[('parameters','0'),('other','0'),('other','1'),('parameters','1')])
        self.assertEqual(setup.state(self.params)['status'],'1')
        self.assertEqual(setup.state(self.other)['status'],'1')
    def test_invalid_second_restores_first(self):
        self.second_domain();(self.other/'ready').write_text('N')
        with patch.object(Path,'write_text',lambda path,text,*args,**kwargs:self.update(path,text,*args,**kwargs)),self.assertRaises(RuntimeError):
            setup.set_domains_idle([self.params,self.other])
        self.assertEqual(self.events,[('parameters','0'),('parameters','1')])
    def test_existing_off_stays_off_on_failure(self):
        self.values(held='N',status='0');self.second_domain();(self.other/'ready').write_text('N')
        with self.assertRaises(RuntimeError):setup.set_domains_idle([self.params,self.other])
        self.assertEqual(setup.state(self.params)['status'],'0')
        self.assertEqual(self.events,[])
    def test_both_off_are_idempotent(self):
        self.values(held='N',status='0');self.second_domain()
        (self.other/'held').write_text('N');(self.other/'status').write_text('0')
        setup.set_domains_idle([self.params,self.other])
        self.assertEqual(self.events,[])

    def third_domain(self):
        third=self.base/'third'
        third.mkdir()
        for name,value in {'ready':'N','held':'Y','status':'1','test_error':'0'}.items():
            (third/name).write_text(value)
        return third
    def test_third_failure_restores_both(self):
        self.second_domain();third=self.third_domain()
        with patch.object(Path,'write_text',lambda path,text,*args,**kwargs:self.update(path,text,*args,**kwargs)),self.assertRaises(RuntimeError):
            setup.set_domains_idle([self.params,self.other,third])
        self.assertEqual(self.events,[('parameters','0'),('other','0'),('other','1'),('parameters','1')])
        self.assertEqual(setup.state(self.params)['status'],'1')
        self.assertEqual(setup.state(self.other)['status'],'1')
    def test_failed_rollback_still_restores_first(self):
        self.second_domain();third=self.third_domain()
        def update(path,text,*args,**kwargs):
            if path==self.other/'hold' and text=='1':
                self.events.append(('other','1'))
                raise OSError('Restoration failed.')
            return self.update(path,text,*args,**kwargs)
        with patch.object(Path,'write_text',update),self.assertRaises(BaseExceptionGroup) as result:
            setup.set_domains_idle([self.params,self.other,third])
        self.assertEqual(len(result.exception.exceptions),2)
        self.assertEqual(self.events[-2:],[('other','1'),('parameters','1')])
        self.assertEqual(setup.state(self.params)['status'],'1')
        self.assertEqual(setup.state(self.other)['status'],'0')

    def four_domains(self):
        params=[self.params]
        for name in ('other','third','fourth'):
            path=self.base/name;path.mkdir()
            for field,value in {'ready':'Y','held':'Y','status':'1','test_error':'0'}.items():
                self.original(path/field,value)
            params.append(path)
        return params
    def update_four(self,params,path,text,fail_restore=None):
        if path.name=='hold' and path.parent in params:
            self.events.append((path.parent.name,text))
            if text=='1' and path.parent==fail_restore:
                raise OSError('Restoration failed.')
            for field,value in {'held':'N' if text=='0' else 'Y','status':text,'test_error':'0'}.items():
                self.original(path.parent/field,value)
            return len(text)
        return self.original(path,text)
    def test_four_domains_idle(self):
        params=self.four_domains()
        with patch.object(Path,'write_text',lambda path,text,*args,**kwargs:self.update_four(params,path,text)):
            setup.set_domains_idle(params)
        self.assertEqual(self.events,[(p.name,'0') for p in params])
        self.assertTrue(all(setup.state(p)['status']=='0' for p in params))
    def test_fourth_failure_restores_three(self):
        params=self.four_domains();(params[3]/'ready').write_text('N')
        with patch.object(Path,'write_text',lambda path,text,*args,**kwargs:self.update_four(params,path,text)),self.assertRaises(RuntimeError):
            setup.set_domains_idle(params)
        self.assertEqual(self.events,[(p.name,'0') for p in params[:3]]+[(p.name,'1') for p in reversed(params[:3])])
        self.assertTrue(all(setup.state(p)['status']=='1' for p in params))
    def test_third_restore_failure_keeps_restoring(self):
        params=self.four_domains();(params[3]/'ready').write_text('N')
        with patch.object(Path,'write_text',lambda path,text,*args,**kwargs:self.update_four(params,path,text,params[2])),self.assertRaises(BaseExceptionGroup) as result:
            setup.set_domains_idle(params)
        self.assertEqual(len(result.exception.exceptions),2)
        self.assertEqual(self.events[-3:],[(p.name,'1') for p in reversed(params[:3])])
        self.assertTrue(all(setup.state(p)['status']=='1' for p in params[:2]))
        self.assertEqual(setup.state(params[2])['status'],'0')

    def five_domains(self):
        params=self.four_domains()
        fifth=self.base/'fifth';fifth.mkdir()
        for field,value in {'ready':'Y','held':'Y','status':'1','test_error':'0'}.items():
            self.original(fifth/field,value)
        return params+[fifth]
    def test_five_domains_idle(self):
        params=self.five_domains()
        with patch.object(Path,'write_text',lambda path,text,*args,**kwargs:self.update_four(params,path,text)):
            setup.set_domains_idle(params)
        self.assertEqual(self.events,[(p.name,'0') for p in params])
        self.assertTrue(all(setup.state(p)['status']=='0' for p in params))
    def test_fifth_failure_restores_four(self):
        params=self.five_domains();(params[4]/'ready').write_text('N')
        with patch.object(Path,'write_text',lambda path,text,*args,**kwargs:self.update_four(params,path,text)),self.assertRaises(RuntimeError):
            setup.set_domains_idle(params)
        self.assertEqual(self.events,[(p.name,'0') for p in params[:4]]+[(p.name,'1') for p in reversed(params[:4])])
        self.assertTrue(all(setup.state(p)['status']=='1' for p in params))


    def six_domains(self):
        params=self.five_domains()
        sixth=self.base/'sixth';sixth.mkdir()
        for field,value in {'ready':'Y','held':'Y','status':'1','test_error':'0'}.items():
            self.original(sixth/field,value)
        return params+[sixth]
    def test_six_domains_idle(self):
        params=self.six_domains()
        with patch.object(Path,'write_text',lambda path,text,*args,**kwargs:self.update_four(params,path,text)):
            setup.set_domains_idle(params)
        self.assertEqual(self.events,[(p.name,'0') for p in params])
        self.assertTrue(all(setup.state(p)['status']=='0' for p in params))
    def test_sixth_failure_restores_five(self):
        params=self.six_domains();(params[5]/'ready').write_text('N')
        with patch.object(Path,'write_text',lambda path,text,*args,**kwargs:self.update_four(params,path,text)),self.assertRaises(RuntimeError):
            setup.set_domains_idle(params)
        self.assertEqual(self.events,[(p.name,'0') for p in params[:5]]+[(p.name,'1') for p in reversed(params[:5])])
        self.assertTrue(all(setup.state(p)['status']=='1' for p in params))
    def test_sixth_failure_preserves_existing_off(self):
        params=self.six_domains()
        for p in params[:2]:
            self.original(p/'held','N');self.original(p/'status','0')
        self.original(params[5]/'ready','N')
        with patch.object(Path,'write_text',lambda path,text,*args,**kwargs:self.update_four(params,path,text)),self.assertRaises(RuntimeError):
            setup.set_domains_idle(params)
        self.assertEqual(self.events,[(p.name,'0') for p in params[2:5]]+[(p.name,'1') for p in reversed(params[2:5])])
        self.assertTrue(all(setup.state(p)['status']=='0' for p in params[:2]))

if __name__=='__main__':unittest.main()
