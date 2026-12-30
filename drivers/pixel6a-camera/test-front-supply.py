#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check native front supply order and failures with the actual driver code."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(sys.argv[1])
source = root.joinpath('pixel6a_camera_pmic.c').read_text()
a = source.index('static int write_matrix(')
b = source.index('\n}', a) + 2
write = source[a:b]
header = root.joinpath('front-supply.h').read_text()
code = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <errno.h>
#include <string.h>
typedef uint8_t u8;
typedef uint16_t u16;
#define BIT(n) (1U << (n))
#define ARRAY_SIZE(a) (sizeof(a)/sizeof((a)[0]))
#define DEFINE_MUTEX(name) int name
#define module_param(a,b,c)
static void mutex_lock(int *lock) {(void)lock;}
static void mutex_unlock(int *lock) {(void)lock;}
static void usleep_range(unsigned int a,unsigned int b) {(void)a;(void)b;}
struct gpio_desc {unsigned int index;};
struct i2c_client {int unused;};
struct camera_config {unsigned int num_masks;u8 masks[2];};
static const struct camera_config cameras[]={{2,{2,0x12}}};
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
 assert(data[2]==0 || data[2]==2 || data[2]==0x12);
 send_count++;
 bool fail=send_count==fail_send || permanent_send;
 if(!fail || change_on_error) output=data[2];
 return fail?-EIO:3;
}
static int read_byte(struct i2c_client *dev,u16 reg,u8 *value) {
 assert(dev==&client);read_count++;
 if(read_count==fail_read) return -EIO;
 assert(gpio[0] && gpio[1] && gpio[2]);
 switch(reg) {
 case 0x110d:*value=output;break;
 case 0x2200:*value=bad_factory?129:130;break;
 case 0x2264:*value=1;break;
 case 0x2700:*value=140;break;
 case 0x2763:*value=0;break;
 case 0x22c1:*value=(output&2)?2:0;break;
 case 0x27c1:*value=(output&0x10)?2:0;break;
 default:assert(0);
 }
 return 0;
}
''' + write + header + r'''
static void reset(void) {
 front_pmic=&client;
 for(unsigned int i=0;i<3;i++) {front_lines[i]=&lines[i];gpio[i]=0;}
 front_requested=front_matrix=front_gpio_count=front_on_count=front_off_count=0;
 front_fault=0;output=send_count=read_count=gpio_count=0;
 fail_send=fail_read=fail_gpio=0;permanent_send=bad_factory=false;
}
static void off(void) {
 assert(front_requested==0 && front_matrix==0 && front_gpio_count==0);
 assert(output==0 && !gpio[0] && !gpio[1] && !gpio[2]);
}
int main(void) {
 unsigned int tests=0;
 for(unsigned int first=0;first<2;first++) for(unsigned int last=0;last<2;last++) {
  reset();assert(front_request(first,true)==0);
  assert(output==front_target(BIT(first)));
  assert(front_request(!first,true)==0 && output==0x12 && front_requested==3);
  assert(front_request(last,false)==0);
  assert(output==front_target(BIT(!last)));
  assert(front_request(!last,false)==0);off();tests++;
 }
 reset();
 for(unsigned int i=0;i<5;i++) {assert(!front_request(1,true));assert(!front_request(1,false));off();tests++;}
 assert(front_on_count==5 && front_off_count==5);
 for(unsigned int changes=0;changes<2;changes++) {
  change_on_error=changes;
  for(unsigned int n=1;n<=3;n++) {
   reset();fail_gpio=n;assert(front_request(1,true)==-EIO);off();tests++;
  }
  for(unsigned int n=1;n<=5;n++) {
   reset();fail_read=n;assert(front_request(1,true)==-EIO);off();tests++;
  }
  for(unsigned int n=1;n<=2;n++) {
   reset();fail_send=n;assert(front_request(1,true)==-EIO);off();tests++;
   assert(!front_request(1,true));assert(!front_request(1,false));off();
  }
 }
 for(unsigned int kind=0;kind<2;kind++) {
  reset();assert(!front_request(0,true));
  if(kind) fail_read=read_count+1;else fail_send=send_count+1;
  assert(front_request(1,true)==-EIO);
  assert(front_requested==1 && front_matrix==2 && output==2 && front_gpio_count==3);
  assert(!front_request(0,false));off();tests++;
  reset();assert(!front_request(0,true));assert(!front_request(1,true));
  if(kind) fail_read=read_count+1;else fail_send=send_count+1;
  assert(front_request(1,false)==-EIO);
  assert(front_requested==3 && front_matrix==0x12 && output==0x12);
  assert(!front_request(1,false));assert(!front_request(0,false));off();tests++;
 }
 reset();bad_factory=true;assert(front_request(0,true)==-EINVAL);off();assert(send_count==0);tests++;
 reset();permanent_send=true;assert(front_request(1,true)==-EIO && front_fault==-EIO);
 assert(front_request(0,true)==-EIO);permanent_send=false;
 assert(front_finish()==-EIO);off();tests++;
 for(unsigned int n=1;n<=3;n++) {
  reset();assert(!front_request(0,true));fail_gpio=gpio_count+n;
  assert(front_request(0,false)==-EIO && front_fault==-EIO);
  assert(front_finish()==-EIO);off();tests++;
 }
 reset();assert(front_request(2,true)==-EINVAL);off();tests++;
 printf("%u native front supply order and failure cases pass.\n",tests);
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-front-supply-') as directory:
    work = Path(directory)
    work.joinpath('test.c').write_text(code)
    subprocess.run(['clang', '-std=gnu11', '-Wall', '-Wextra', '-Werror',
                    str(work/'test.c'), '-o', str(work/'test')], check=True)
    subprocess.run([str(work/'test')], check=True)
