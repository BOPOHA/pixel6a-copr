#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test actual camera output validation and power cleanup without hardware."""
import subprocess
import sys
import tempfile
from pathlib import Path

source = (Path(sys.argv[1]) / 'pixel6a_camera_pmic.c').read_text()
a = source.index('struct camera_config {')
b = source.index('/* Write only', a)
configs = source[a:b]
a = source.index('static int write_matrix(')
b = source.index('\n}', a) + 2
write = source[a:b]
a = source.index('\tif (io_enabled && !native_mode()) {', source.index('cleanup:'))
b = source.index('\n    if (io_enabled && native_mode()) {', a)
cleanup = source[a:b]
code = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stddef.h>
#include <errno.h>
#include <string.h>
typedef uint8_t u8;
typedef uint16_t u16;
#define BIT(n) (1U << (n))
#define CLK_GOUT_CMU_CIS_CLK0 0
#define CLK_GOUT_CMU_CIS_CLK1 1
#define CLK_GOUT_CMU_CIS_CLK3 3
static const unsigned char front_fdt[]={0},rear386_fdt[]={0},rear363_fdt[]={0};
static const unsigned char front_stream_fdt[]={0},rear386_stream_fdt[]={0},rear363_stream_fdt[]={0};
struct i2c_client { int unused; };
struct regulator { int unused; };
static u8 output;
static int send_error,read_error,send_count,disable_count;
static bool check_no_enable;
static int i2c_master_send(struct i2c_client *client,const u8 *data,size_t size) {
 (void)client;assert(size==3 && data[0]==0x11 && data[1]==0x0d);send_count++;
 if(send_error) return send_error;
 if(check_no_enable) assert((data[2] | output)==output);
 output=data[2];return 3;
}
static int read_byte(struct i2c_client *client,u16 reg,u8 *value) {
 (void)client;assert(reg==0x110d);if(read_error) return read_error;*value=output;return 0;
}
static int regulator_disable(struct regulator *io) {(void)io;disable_count++;return 0;}
static int regulator_is_enabled(struct regulator *io) {(void)io;return 0;}
static void usleep_range(int low,int high) {(void)low;(void)high;}
''' + configs + write + '''
static bool native_mode(void) {return false;}
static int cleanup_io(const struct camera_config *cfg,unsigned int powered_steps,bool matrix_uncertain) {
 struct i2c_client client={0},*pmic=&client;
 struct regulator regulator={0},*io=&regulator;
 int ret=0,error,io_before=0;
 bool io_enabled=true;
 u8 matrix_after;
''' + cleanup + r'''
 return ret;
}
int main(void) {
 const u8 expected[3][5]={{2,0x12},{1,0x21},{4,0x44,0x45,0x4d,0x6d}};
 const unsigned int lengths[]={2,2,5};
 struct i2c_client client={0};unsigned int tests=0;
 for(unsigned int camera=0;camera<3;camera++) {
  const struct camera_config *cfg=&cameras[camera];
  assert(cfg->num_masks==lengths[camera]);
  assert(!memcmp(cfg->masks,expected[camera],lengths[camera]));
  for(unsigned int value=0;value<256;value++) {
   bool allowed=value==0;
   for(unsigned int i=0;i<lengths[camera];i++) allowed|=value==expected[camera][i];
   send_count=0;assert(write_matrix(&client,cfg,value)==(allowed?0:-EINVAL));
   assert(send_count==(allowed?1:0));tests++;
  }
  for(unsigned int steps=0;steps<=lengths[camera];steps++) {
   output=steps?expected[camera][steps-1]:0;disable_count=0;check_no_enable=true;
   assert(cleanup_io(cfg,steps,false)==0);assert(output==0 && disable_count==1);tests++;
  }
  output=cfg->masks[lengths[camera]-1];
  assert(cleanup_io(cfg,0,true)==0);assert(output==0);tests++;
  check_no_enable=false;send_error=-EIO;
  assert(write_matrix(&client,cfg,0)==-EIO);tests++;
  send_error=1;assert(write_matrix(&client,cfg,0)==-EIO);tests++;
  send_error=0;read_error=-EIO;
  assert(write_matrix(&client,cfg,0)==-EIO);tests++;
  read_error=0;
 }
 printf("%u camera output and cleanup cases pass.\n",tests);
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-camera-power-') as folder:
    work = Path(folder)
    (work / 'test.c').write_text(code)
    subprocess.run(['clang', '-std=c11', '-Wall', '-Wextra', '-Werror', '-O2', str(work / 'test.c'), '-o', str(work / 'test')], check=True)
    subprocess.run([str(work / 'test')], check=True)
