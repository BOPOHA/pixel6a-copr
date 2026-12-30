#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check native camera detach errors and idle CSI shutdown with actual C code."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).parent
source = (root / 'pixel6a_camera_pmic.c').read_text()
a = source.index('static int detach_startup(')
b = source.index('\n}', a) + 2
detach = source[a:b]
code = r'''
#include <assert.h>
#include <stdbool.h>
#include <errno.h>
#include <stdio.h>
static bool startup_active, startup_detaching;
static int startup_lock, calls, releases, failure;
struct kernel_param { int unused; };
#define THIS_MODULE ((void *)1)
#define WRITE_ONCE(value,new) ((value)=(new))
static void mutex_lock(int *lock) { (void)lock; }
static void mutex_unlock(int *lock) { (void)lock; }
static int kstrtobool(const char *value, bool *result) {
 if (*value!='Y' && *value!='N') return -EINVAL;
 *result=*value=='Y';return 0;
}
static int camera_pmic_run(void) { calls++; return failure; }
static void module_put(void *module) { assert(module==THIS_MODULE);releases++; }
''' + detach + r'''
static void reset(void) { startup_active=true;startup_detaching=false;calls=releases=failure=0; }
int main(void) {
 reset();assert(detach_startup("Y",0)==0 && calls==1 && releases==1 && !startup_active);
 assert(detach_startup("Y",0)==-EINVAL && calls==1 && releases==1);
 reset();assert(detach_startup("N",0)==-EINVAL && calls==0 && releases==0);
 reset();assert(detach_startup("bad",0)==-EINVAL && calls==0 && releases==0);
 reset();startup_active=false;assert(detach_startup("Y",0)==-EINVAL && calls==0);
 reset();failure=-EIO;assert(detach_startup("Y",0)==-EIO && calls==1 && releases==0 && startup_active);
 assert(detach_startup("Y",0)==-EINVAL && calls==1 && releases==0);
 puts("Seven native camera detach and failure cases pass.");
}
'''
receiver = (root / 'gs101_csis_drv.c').read_text()
a = receiver.index('    if (action == 7 || action == 8) {')
b = receiver.index('    if (action > 6)', a)
shutdown = receiver[a:b]
a = receiver.index('validate:\n', b)
b = receiver.index('    if (action != 7', a)
validate = receiver[a:b]
code2 = r'''
#include <assert.h>
#include <stdbool.h>
#include <errno.h>
#include <stdio.h>
struct queue { bool streaming; unsigned int type; };
struct gs101_csis { int vlock; struct queue queue; unsigned int frames_done;
 bool canary_off,dma_storm,storm,storm_all,dma_fault;
 unsigned int src0_bits[32],src1_bits[32]; };
static int stops, failure;
static void mutex_lock(int *lock) { (void)lock; }
static void mutex_unlock(int *lock) { (void)lock; }
static bool vb2_is_streaming(struct queue *queue) { return queue->streaming; }
static int vb2_streamoff(struct queue *queue,unsigned int type) {
 assert(type==queue->type);stops++;if(failure)return failure;queue->streaming=false;return 0;
}
static int shutdown(unsigned int action,struct gs101_csis *c) {
 int ret=0;unsigned int bit;
''' + shutdown + '    return -EINVAL;\n' + validate + r'''
return ret;
}
int main(void) {
 struct gs101_csis c={0};
 assert(shutdown(8,&c)==0 && stops==0);
 assert(shutdown(7,&c)==-ENODATA);
 c.queue.streaming=true;assert(shutdown(8,&c)==0 && stops==1 && !c.queue.streaming);
 c.queue.streaming=true;failure=-EIO;assert(shutdown(8,&c)==-EIO && stops==2);
 failure=0;c.queue.streaming=false;
 bool *faults[]={&c.canary_off,&c.dma_storm,&c.storm,&c.storm_all,&c.dma_fault};
 for (unsigned int i=0;i<5;i++) { *faults[i]=true;assert(shutdown(8,&c)==-EIO);*faults[i]=false; }
 c.src0_bits[3]=1;assert(shutdown(8,&c)==0);
 c.src0_bits[1]=1;assert(shutdown(8,&c)==-EIO);c.src0_bits[1]=0;
 c.src1_bits[6]=1;assert(shutdown(8,&c)==-EIO);c.src1_bits[6]=0;
 c.frames_done=1;assert(shutdown(7,&c)==0);
 puts("Thirteen CSI idle shutdown and fault cases pass.");
}
'''
for name, content in (('detach', code), ('shutdown', code2)):
    with tempfile.TemporaryDirectory(prefix='pixel6a-camera-startup-') as work:
        path = Path(work)
        (path / 'test.c').write_text(content)
        subprocess.run(['clang', '-std=c11', '-Wall', '-Wextra', '-Werror', '-Wno-unused-parameter', str(path / 'test.c'), '-o', str(path / 'test')], check=True)
        subprocess.run([str(path / 'test')], check=True)
