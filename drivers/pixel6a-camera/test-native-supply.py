#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check native supply order and failures with the actual driver code."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(sys.argv[1])
source = root.joinpath('pixel6a_camera_pmic.c').read_text()
a = source.index('static int write_matrix(')
b = source.index('\n}', a) + 2
write = source[a:b]
header = root.joinpath('native-supply.h').read_text()
code = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <errno.h>
#include <string.h>
typedef uint8_t u8;
typedef uint16_t u16;
#define READ_ONCE(value) (value)
#define BIT(n) (1U << (n))
#define ARRAY_SIZE(a) (sizeof(a)/sizeof((a)[0]))
#define DEFINE_MUTEX(name) int name
#define module_param(a,b,c)
static void mutex_lock(int *lock) {(void)lock;}
static void mutex_unlock(int *lock) {(void)lock;}
static void usleep_range(unsigned int a,unsigned int b) {(void)a;(void)b;}
struct gpio_desc {unsigned int index;};
struct i2c_client {int unused;};
struct camera_config {unsigned int num_masks;u8 masks[5];};
static const struct camera_config cameras[]={{2,{2,0x12}}, {2,{1,0x21}}, {5,{4,0x44,0x45,0x4d,0x6d}}};
static unsigned int sensor_index, native_owner;
static struct i2c_client client;
static struct gpio_desc lines[3]={{0},{1},{2}};
static unsigned int gpio[3],output,send_count,read_count,gpio_count;
static unsigned int fail_send,fail_read,fail_gpio;
static bool change_on_error=true,permanent_send,bad_factory;
static int gpiod_set_value_cansleep(struct gpio_desc *line,int value) {
 gpio_count++;
 bool fail=gpio_count==fail_gpio;
 if(!fail || change_on_error) gpio[line->index]=value;
 return fail?-EIO:0;
}
static int i2c_master_send(struct i2c_client *dev,const u8 *data,unsigned int size) {
 assert(dev==&client && size==3 && data[0]==0x11 && data[1]==0x0d);
 assert(gpio[0] && gpio[1] && gpio[2]);
 const struct camera_config *cfg=&cameras[native_owner<3?native_owner:sensor_index];
 bool valid=data[2]==0;
 for(unsigned int i=0;i<cfg->num_masks;i++) if(data[2]==cfg->masks[i]) valid=true;
 assert(valid);
 unsigned int before=0,after=0;
 for(unsigned int i=0;i<cfg->num_masks;i++) {
  if(output==cfg->masks[i]) before=i+1;
  if(data[2]==cfg->masks[i]) after=i+1;
 }
 assert(before==after || before+1==after || after+1==before);
 send_count++;
 bool fail=send_count==fail_send || permanent_send;
 if(!fail || change_on_error) output=data[2];
 return fail?-EIO:3;
}
static int read_byte(struct i2c_client *dev,u16 reg,u8 *value) {
 assert(dev==&client);read_count++;
 if(read_count==fail_read) return -EIO;
 assert(gpio[0] && gpio[1] && gpio[2]);
 const u16 bases[]={0x2000,0x2200,0x2300,0x2500,0x2700,0x2900,0x3100};
 const u8 values[]={130,130,165,60,140,140,60};
 if(reg==0x110d) {*value=output;return 0;}
 for(unsigned int i=0;i<7;i++) {
  if(reg==bases[i]) {*value=bad_factory?values[i]-1:values[i];return 0;}
  if(reg==bases[i]+0xc1) {*value=(output&BIT(i))?2:0;return 0;}
  if(reg==bases[i]+0x64 && i<2) {*value=1;return 0;}
  if(reg==bases[i]+0x63 && (i==4 || i==5)) {*value=0;return 0;}
 }
 assert(0);
 return 0;
}
''' + write + header + r'''
static void reset(void) {
 native_pmic=&client;
 for(unsigned int i=0;i<3;i++) {native_lines[i]=&lines[i];gpio[i]=0;}
 native_owner=3;native_requested=native_matrix=native_gpio_count=native_on_count=native_off_count=0;
 native_fault=0;output=send_count=read_count=gpio_count=0;
 fail_send=fail_read=fail_gpio=0;permanent_send=bad_factory=false;
}
static void off(void) {
 assert(native_requested==0 && native_matrix==0 && native_gpio_count==0);
 assert(output==0 && !gpio[0] && !gpio[1] && !gpio[2]);
}
static unsigned int run_cases(void) {
 unsigned int tests=0;
 unsigned int full=cameras[sensor_index].masks[cameras[sensor_index].num_masks-1];
 unsigned int analog=cameras[sensor_index].masks[0];
 for(unsigned int first=0;first<2;first++) for(unsigned int last=0;last<2;last++) {
  reset();assert(native_request(sensor_index,first,true)==0);
  assert(output==native_target(BIT(first)));
  assert(native_request(sensor_index,!first,true)==0 && output==full && native_requested==3);
  assert(native_request(sensor_index,last,false)==0);
  assert(output==native_target(BIT(!last)));
  assert(native_request(sensor_index,!last,false)==0);off();tests++;
 }
 reset();
 for(unsigned int i=0;i<5;i++) {assert(!native_request(sensor_index,1,true));assert(!native_request(sensor_index,1,false));off();tests++;}
 assert(native_on_count==5 && native_off_count==5);
 for(unsigned int changes=0;changes<2;changes++) {
  change_on_error=changes;
  for(unsigned int n=1;n<=3;n++) {
   reset();fail_gpio=n;assert(native_request(sensor_index,1,true)==-EIO);off();tests++;
  }
  reset();assert(!native_request(sensor_index,1,true));unsigned int reads=read_count;
  for(unsigned int n=1;n<=reads;n++) {
   reset();fail_read=n;assert(native_request(sensor_index,1,true)==-EIO);off();tests++;
  }
  for(unsigned int n=1;n<=cameras[sensor_index].num_masks;n++) {
   reset();fail_send=n;assert(native_request(sensor_index,1,true)==-EIO);off();tests++;
   assert(!native_request(sensor_index,1,true));assert(!native_request(sensor_index,1,false));off();
  }
 }
 for(unsigned int kind=0;kind<2;kind++) {
  reset();assert(!native_request(sensor_index,0,true));
  if(kind) fail_read=read_count+1;else fail_send=send_count+1;
  assert(native_request(sensor_index,1,true)==-EIO);
  assert(native_requested==1 && native_matrix==analog && output==analog && native_gpio_count==3);
  assert(!native_request(sensor_index,0,false));off();tests++;
  reset();assert(!native_request(sensor_index,0,true));assert(!native_request(sensor_index,1,true));
  if(kind) fail_read=read_count+1;else fail_send=send_count+1;
  assert(native_request(sensor_index,1,false)==-EIO);
  assert(native_requested==3 && native_matrix==full && output==full);
  assert(!native_request(sensor_index,1,false));assert(!native_request(sensor_index,0,false));off();tests++;
 }
 reset();bad_factory=true;assert(native_request(sensor_index,0,true)==-EINVAL);off();assert(send_count==0);tests++;
 reset();permanent_send=true;assert(native_request(sensor_index,1,true)==-EIO && native_fault==-EIO);
 assert(native_request(sensor_index,0,true)==-EIO);permanent_send=false;
 assert(native_finish()==-EIO);off();tests++;
 for(unsigned int n=1;n<=3;n++) {
  reset();assert(!native_request(sensor_index,0,true));fail_gpio=gpio_count+n;
  assert(native_request(sensor_index,0,false)==-EIO && native_fault==-EIO);
  assert(native_finish()==-EIO);off();tests++;
 }
 reset();assert(native_request(sensor_index,2,true)==-EINVAL);off();tests++;
 return tests;
}
int main(void) {
 unsigned int tests=0;
 sensor_index=0;tests+=run_cases();
 sensor_index=2;tests+=run_cases();
 reset();assert(!native_request(0,1,true));
 assert(native_request(2,0,true)==-EBUSY && native_owner==0 && native_requested==2 && output==0x12);
 assert(!native_request(2,1,false) && native_owner==0 && native_requested==2 && output==0x12);
 assert(!native_request(0,1,false));off();assert(native_owner==3);tests++;
 assert(!native_request(2,1,true) && output==0x6d);
 assert(native_request(0,1,true)==-EBUSY && native_owner==2 && output==0x6d);
 assert(!native_request(2,1,false));off();assert(native_owner==3);tests++;
 assert(native_step(0x80,0)==-EINVAL && native_step(0,0x80)==-EINVAL);tests++;
 assert(native_request(3,1,true)==-EINVAL);off();tests++;
 printf("%u native front and main supply order and failure cases pass.\n",tests);
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-native-supply-') as directory:
    work = Path(directory)
    work.joinpath('test.c').write_text(code)
    subprocess.run(['clang', '-std=gnu11', '-Wall', '-Wextra', '-Werror',
                    str(work/'test.c'), '-o', str(work/'test')], check=True)
    subprocess.run([str(work/'test')], check=True)
