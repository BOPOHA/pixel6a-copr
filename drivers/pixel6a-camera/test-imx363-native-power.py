#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check main sensor power errors with the actual driver functions."""
from pathlib import Path
import subprocess
import tempfile
root = Path(__file__).parent
source = root.joinpath('imx363.c').read_text()
a = source.index('static int imx363_power_on(')
b = source.index('static int imx363_set_stream(', a)
code = r'''
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdio.h>
struct v4l2_subdev {int unused;};
struct imx363 {int supplies[3],reset_gpio,clk;};
struct device {int unused;};
static struct imx363 sensor;
static struct v4l2_subdev subdev;
static int supply_state,reset_state,clock_state,calls,fail_at,disable_error;
#define IMX363_NUM_SUPPLIES 3
#define dev_err(...) ((void)0)
static struct v4l2_subdev *dev_get_drvdata(struct device *dev) {(void)dev;return &subdev;}
static struct imx363 *to_imx363(struct v4l2_subdev *sd) {(void)sd;return &sensor;}
static void usleep_range(int a,int b) {(void)a;(void)b;}
static int regulator_bulk_enable(int count,int *supplies) {
 assert(count==3 && supplies==sensor.supplies);calls++;
 if(calls==fail_at)return -EIO;supply_state=1;return 0;
}
static int regulator_bulk_disable(int count,int *supplies) {
 assert(count==3 && supplies==sensor.supplies);
 if(disable_error)return disable_error;supply_state=0;return 0;
}
static int gpiod_set_value_cansleep(int gpio,int value) {
 assert(gpio==sensor.reset_gpio);calls++;reset_state=value;
 return calls==fail_at?-EIO:0;
}
static int clk_prepare_enable(int clk) {
 assert(clk==sensor.clk);calls++;if(calls==fail_at)return -EIO;clock_state=1;return 0;
}
static void clk_disable_unprepare(int clk) {assert(clk==sensor.clk);clock_state=0;}
''' + source[a:b] + r'''
static void clean(void) {calls=fail_at=disable_error=0;supply_state=reset_state=clock_state=0;}
int main(void) {
 struct device dev={0};unsigned int tests=0;
 clean();assert(!imx363_power_on(&dev));assert(supply_state && reset_state && clock_state);
 assert(!imx363_power_off(&dev));assert(!supply_state && !reset_state && !clock_state);tests++;
 for(int n=1;n<=3;n++) {
  clean();fail_at=n;assert(imx363_power_on(&dev)==-EIO);
  assert(!supply_state && !reset_state && !clock_state);tests++;
 }
 clean();assert(!imx363_power_on(&dev));disable_error=-EIO;
 assert(imx363_power_off(&dev)==-EIO && supply_state && !reset_state && !clock_state);tests++;
 clean();assert(!imx363_power_on(&dev));fail_at=calls+1;
 assert(imx363_power_off(&dev)==-EIO && !supply_state && !reset_state && !clock_state);tests++;
 printf("%u main sensor native power and failure cases pass.\n",tests);
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-main-power-') as work:
    path = Path(work)
    path.joinpath('test.c').write_text(code)
    subprocess.run(['clang', '-std=gnu11', '-Wall', '-Wextra', '-Werror', str(path/'test.c'), '-o', str(path/'test')], check=True)
    subprocess.run([str(path/'test')], check=True)
