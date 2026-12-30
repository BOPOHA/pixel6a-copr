#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check media publication and removal in the actual CSI callbacks."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(sys.argv[1]) if len(sys.argv) == 2 else Path(__file__).parent
source = (root / 'gs101_csis_drv.c').read_text()
start = source.index('static void gs101_csis_media_unpublish(')
end = source.index('\nstatic const struct v4l2_async_notifier_operations', start)
functions = source[start:end]
code = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
struct media_device { int value; };
struct v4l2_device { int value; };
struct v4l2_async_notifier { int value; };
struct v4l2_async_connection { int value; };
struct v4l2_subdev { int value; };
struct gs101_csis {
 bool media_registered;
 struct media_device mdev;
 struct v4l2_device v4l2_dev;
 struct v4l2_async_notifier notifier;
};
static struct gs101_csis camera;
#define container_of(pointer, type, member) (&camera)
static int subdev_error, media_error, registrations, removals, detached;
static unsigned int order, subdev_order, media_order, remove_order, detach_order;
static int v4l2_device_register_subdev_nodes(struct v4l2_device *device) {
 assert(device == &camera.v4l2_dev); subdev_order = ++order;
 return subdev_error;
}
static int media_device_register(struct media_device *device) {
 assert(device == &camera.mdev); media_order = ++order;
 registrations++; return media_error;
}
static void media_device_unregister(struct media_device *device) {
 assert(device == &camera.mdev); removals++; remove_order = ++order;
}
static void gs101_csis_detach_sensor(struct gs101_csis *device, struct v4l2_subdev *sensor) {
 assert(device == &camera && sensor); detached++; detach_order = ++order;
}
''' + functions + r'''
static void reset(void) {
 camera.media_registered = false;
 subdev_error = media_error = registrations = removals = detached = 0;
 order = subdev_order = media_order = remove_order = detach_order = 0;
}
int main(void) {
 struct v4l2_subdev sensor;
 reset(); subdev_error = -5;
 assert(gs101_csis_complete(&camera.notifier) == -5);
 assert(!camera.media_registered && registrations == 0);
 reset(); media_error = -12;
 assert(gs101_csis_complete(&camera.notifier) == -12);
 assert(!camera.media_registered && registrations == 1 && subdev_order < media_order);
 media_error = 0;
 assert(gs101_csis_complete(&camera.notifier) == 0 && camera.media_registered);
 assert(registrations == 2);
 reset();
 assert(gs101_csis_complete(&camera.notifier) == 0 && camera.media_registered);
 assert(registrations == 1 && subdev_order < media_order);
 assert(gs101_csis_complete(&camera.notifier) == 0 && registrations == 1);
 gs101_csis_unbind(&camera.notifier, &sensor, NULL);
 assert(!camera.media_registered && removals == 1 && detached == 1);
 assert(remove_order < detach_order);
 gs101_csis_media_unpublish(&camera);
 assert(removals == 1);
 reset(); gs101_csis_unbind(&camera.notifier, &sensor, NULL);
 assert(removals == 0 && detached == 1);
 puts("Eight CSI publication, error, retry, and removal cases pass.");
 return 0;
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-camera-publication-') as work:
    path = Path(work)
    (path / 'test.c').write_text(code)
    subprocess.run(['clang', '-std=gnu11', '-Wall', '-Wextra', '-Werror',
                    '-Wno-unused-parameter', str(path / 'test.c'),
                    '-o', str(path / 'test')], check=True)
    subprocess.run([str(path / 'test')], check=True)
