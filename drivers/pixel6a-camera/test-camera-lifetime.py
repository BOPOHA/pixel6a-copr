#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check actual sensor lifetime callbacks with both release orders."""
from pathlib import Path
import subprocess
import sys
import tempfile
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent
for name in (sys.argv[2:] or ('imx363','imx386')):
    source=(root/(name+'.c')).read_text()
    start=source.index('static void '+name+'_free(')
    end=source.index('static const struct v4l2_subdev_internal_ops',start)
    functions=source[start:end]
    code=r'''
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
struct kref { int refs; };
struct media_entity { int value; };
struct v4l2_subdev { struct media_entity entity; void *ctrl_handler; };
struct SENSOR { struct kref ref; bool cleanup_ready; struct v4l2_subdev sd; int mutex; };
#define container_of(ptr,type,member) ((type *)((char *)(ptr)-offsetof(type,member)))
static struct SENSOR camera;
static int freed, entities, controls, states, mutexes;
static struct SENSOR *to_SENSOR(struct v4l2_subdev *sd) { return container_of(sd,struct SENSOR,sd); }
static void kref_get(struct kref *ref) { assert(ref->refs>0); ref->refs++; }
static void kref_put(struct kref *ref,void (*release)(struct kref *)) { assert(ref->refs>0); if (--ref->refs==0) release(ref); }
static void kfree(void *ptr) { assert(ptr==&camera); freed++; }
static void media_entity_cleanup(struct media_entity *entity) { assert(entity==&camera.sd.entity); entities++; }
static void v4l2_ctrl_handler_free(void *handler) { assert(handler==&camera); controls++; }
static void v4l2_subdev_cleanup(struct v4l2_subdev *sd) { assert(sd==&camera.sd); states++; }
static void mutex_destroy(int *mutex) { assert(mutex==&camera.mutex); mutexes++; }
'''.replace('SENSOR',name)+functions+r'''
static void reset(bool ready) { camera.ref.refs=1; camera.cleanup_ready=ready; camera.sd.ctrl_handler=&camera; freed=entities=controls=states=mutexes=0; }
int main(void) {
 reset(true); assert(SENSOR_subdev_registered(&camera.sd)==0 && camera.ref.refs==2);
 SENSOR_driver_release(&camera); assert(camera.ref.refs==1 && freed==0 && controls==0);
 SENSOR_subdev_release(&camera.sd); assert(freed==1 && entities==1 && controls==1);
 reset(true); SENSOR_subdev_registered(&camera.sd); SENSOR_subdev_release(&camera.sd);
 assert(camera.ref.refs==1 && freed==0 && entities==0);
 SENSOR_driver_release(&camera); assert(freed==1 && entities==1 && controls==1);
 reset(false); SENSOR_driver_release(&camera); assert(freed==1 && entities==0 && controls==0);
 reset(true); for (int i=0;i<2;i++) { SENSOR_subdev_registered(&camera.sd); SENSOR_subdev_release(&camera.sd); assert(camera.ref.refs==1 && freed==0); }
 SENSOR_driver_release(&camera); assert(freed==1 && controls==1);
 puts("SENSOR: release order, deferred cleanup, probe failure, and rebind pass.");
 return 0;
}
'''.replace('SENSOR',name)
    with tempfile.TemporaryDirectory(prefix='pixel6a-camera-lifetime-') as work:
        path=Path(work)
        (path/'test.c').write_text(code)
        subprocess.run(['clang','-std=gnu11','-Wall','-Wextra','-Werror','-Wno-unused-function',str(path/'test.c'),'-o',str(path/'test')],check=True)
        subprocess.run([str(path/'test')],check=True)
core=root.parent/'v4l2-core/v4l2-device.c'
if core.exists():
    source=core.read_text()
    start=source.index('static void v4l2_subdev_release(')
    end=source.index('\n}',start)+2
    function=source[start:end]
    code=r'''
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
struct module { int value; };
struct v4l2_subdev;
struct v4l2_subdev_internal_ops { void (*release)(struct v4l2_subdev *); };
struct v4l2_subdev { bool owner_v4l2_dev; struct module *owner; struct v4l2_subdev_internal_ops *internal_ops; void *devnode; };
static struct module owner;
static struct v4l2_subdev camera;
static int releases, put_count;
static void module_put(struct module *module) { assert(module==&owner || module==NULL); put_count++; }
static void release(struct v4l2_subdev *sd) { assert(sd==&camera && sd->devnode==NULL); releases++; sd->devnode=(void *)1; }
'''+function+r'''
int main(void) {
 struct v4l2_subdev_internal_ops ops={.release=release};
 camera.owner=&owner; camera.internal_ops=&ops; camera.devnode=(void *)2;
 v4l2_subdev_release(&camera);
 assert(releases==1 && put_count==1 && camera.devnode==(void *)1);
 camera.owner_v4l2_dev=true; camera.devnode=(void *)2;
 v4l2_subdev_release(&camera); assert(releases==2 && put_count==2);
 camera.internal_ops=NULL; camera.devnode=(void *)2;
 v4l2_subdev_release(&camera); assert(releases==2 && put_count==3 && camera.devnode==NULL);
 puts("V4L2 clears the device node before release and does not write it after release.");
 return 0;
}
'''
    with tempfile.TemporaryDirectory(prefix='pixel6a-v4l2-lifetime-') as work:
        path=Path(work);(path/'test.c').write_text(code)
        subprocess.run(['clang','-std=gnu11','-Wall','-Wextra','-Werror',str(path/'test.c'),'-o',str(path/'test')],check=True)
        subprocess.run([str(path/'test')],check=True)
