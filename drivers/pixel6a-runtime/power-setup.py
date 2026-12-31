#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Keep unused local domains off after protected startup."""
import fcntl
import os
from pathlib import Path
import runpy
import subprocess

DOMAINS=('gdc','mcsc','bo','g3aa','tnr','tpu')

def state(params):
    return {name:(params/name).read_text().strip() for name in ('ready','held','status','test_error')}

def set_idle(params):
    values=state(params)
    if values['ready']!='Y' or values['test_error']!='0':
        raise RuntimeError('The power provider is not ready.')
    if values['held']=='N' and values['status']=='0':
        return
    if values['held']!='Y' or values['status']!='1':
        raise RuntimeError('The power state is invalid.')
    try:
        (params/'hold').write_text('0')
        values=state(params)
        if values['held']!='N' or values['status']!='0' or values['test_error']!='0':
            raise RuntimeError('The power domain did not turn off.')
    except BaseException:
        (params/'hold').write_text('1')
        raise

def verify_module(kernel,path,notes):
    if kernel['build_note'](notes) not in path.read_bytes():
        raise RuntimeError('The power module differs from the installed RPM.')

def set_domains_idle(params_list):
    changed=[]
    try:
        for params in params_list:
            before=state(params)
            set_idle(params)
            if before['held']=='Y':
                changed.append(params)
    except BaseException as error:
        errors=[error]
        for params in reversed(changed):
            try:
                (params/'hold').write_text('1')
            except BaseException as restore_error:
                errors.append(restore_error)
        if len(errors)>1:
            raise BaseExceptionGroup('Power restoration failed.',errors)
        raise

def load_module(kernel,domain):
    name='pixel6a_'+domain+'_power'
    params=Path('/sys/module')/name/'parameters'
    module=Path(subprocess.check_output(['modinfo','-n',name],text=True).strip())
    expected=Path('/usr/lib/modules')/os.uname().release/'updates/pixel6a-power'/(name+'.ko')
    if module.resolve()!=expected.resolve():
        raise RuntimeError('Use the installed power driver path.')
    if not params.exists():
        subprocess.run(['modprobe',name,'enable=1'],check=True,timeout=10)
    verify_module(kernel,module,(params.parent/'notes/.note.gnu.build-id').read_bytes())
    return params

def main():
    if os.geteuid()!=0 or not Path('/.pixel6a-fedora-root').is_file():
        raise RuntimeError('Run this helper on the Fedora root filesystem.')
    if b'google,gs101-bluejay' not in Path('/sys/firmware/devicetree/base/compatible').read_bytes().split(b'\0'):
        raise RuntimeError('Use a Pixel 6a Bluejay device.')
    with open('/run/pixel6a-power-setup.lock','w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        kernel=runpy.run_path('/usr/libexec/pixel6a/running-kernel.py',run_name='pixel6a_kernel_check')
        kernel['main']()
        for unit in ('pixel6a-cpu-guard','pixel6a-charge-policy.timer','pixel6a-audio-ready'):
            subprocess.run(['systemctl','is-active','--quiet',unit],check=True)
        subprocess.run(['rpm','-V','pixel6a-power'],check=True)
        params=[load_module(kernel,domain) for domain in DOMAINS]
        set_domains_idle(params)
        print('The unused GDC, MCSC, BO, G3AA, TNR, and TPU domains are off. Protection remains active.')

if __name__=='__main__':
    main()
