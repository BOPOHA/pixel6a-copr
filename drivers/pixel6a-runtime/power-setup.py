#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Keep the unused GDC domain off after protected startup."""
import fcntl
import os
from pathlib import Path
import runpy
import subprocess

PARAMS=Path('/sys/module/pixel6a_gdc_power/parameters')

def state(params):
    return {name:(params/name).read_text().strip() for name in ('ready','held','status','test_error')}

def set_idle(params):
    values=state(params)
    if values['ready']!='Y' or values['test_error']!='0':
        raise RuntimeError('The GDC provider is not ready.')
    if values['held']=='N' and values['status']=='0':
        return
    if values['held']!='Y' or values['status']!='1':
        raise RuntimeError('The GDC power state is invalid.')
    try:
        (params/'hold').write_text('0')
        values=state(params)
        if values['held']!='N' or values['status']!='0' or values['test_error']!='0':
            raise RuntimeError('The GDC domain did not turn off.')
    except BaseException:
        (params/'hold').write_text('1')
        raise

def verify_module(kernel,path,notes):
    if kernel['build_note'](notes) not in path.read_bytes():
        raise RuntimeError('The GDC module differs from the installed RPM.')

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
        module=Path(subprocess.check_output(['modinfo','-n','pixel6a_gdc_power'],text=True).strip())
        expected=Path('/usr/lib/modules')/os.uname().release/'updates/pixel6a-power/pixel6a_gdc_power.ko'
        if module.resolve()!=expected.resolve():
            raise RuntimeError('Use the installed GDC driver path.')
        if not PARAMS.exists():
            subprocess.run(['modprobe','pixel6a_gdc_power','enable=1'],check=True,timeout=10)
        verify_module(kernel,module,Path('/sys/module/pixel6a_gdc_power/notes/.note.gnu.build-id').read_bytes())
        set_idle(PARAMS)
        print('The unused GDC domain is off. Protection remains active.')

if __name__=='__main__':
    main()
