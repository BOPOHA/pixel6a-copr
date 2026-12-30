#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test the actual sensor clock checks without hardware access."""
from pathlib import Path
import subprocess
import sys
import tempfile

root=Path(sys.argv[1])
s=(root/'imx363.c').read_text()
a=s.index('\timx363->clk =',s.index('static int imx363_probe'))
b=s.index('\n\tendpoint =',a)
rear=s[a:b]
assert 'clk_set_rate(' not in rear
s=(root/'imx386.c').read_text()
a=s.index('\timx386->clk =',s.index('static int imx386_probe'))
b=s.index('\n\tret = devm_regulator_bulk_get_const',a)
wide=s[a:b]
prefix=r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <errno.h>
#include <stdio.h>
struct device {int unused;};
struct i2c_client {struct device dev;};
struct clk {unsigned long rate;};
static struct clk clock_value;
static bool fail_clock;
struct imx363 {unsigned int num_modes,num_link_freqs;struct clk *clk;const void *link_freq_configs,*link_freq_menu_items;};
struct imx386 {struct clk *clk;};
static const int link_freq_configs_24[]={1},link_freq_menu_items_24[]={2,3},link_freq_menu_items_24_576[]={4};
const int supported_modes[]={1,2};
#define ARRAY_SIZE(a) (sizeof(a)/sizeof((a)[0]))
static struct clk *devm_v4l2_sensor_clk_get(struct device *dev,const char *id) {
 (void)dev;(void)id;return fail_clock ? NULL : &clock_value;
}
#define IS_ERR(p) (!(p))
#define PTR_ERR(p) (-EIO)
static int dev_err_probe(struct device *dev,int error,const char *fmt) {(void)dev;(void)fmt;return error;}
#define dev_err(...) do { } while(0)
static unsigned long clk_get_rate(struct clk *clk) {assert(clk==&clock_value);return clk->rate;}
'''
code=prefix+'''static int check_rear(struct i2c_client *client,struct imx363 *imx363) {
unsigned long val;
'''+rear+'''return 0;
}
static int check_wide(struct device *dev,struct imx386 *imx386) {
'''+wide+'''return 0;
}
'''+r'''
int main(void) {
 struct i2c_client client={0};struct imx363 rear={0};struct imx386 wide={0};
 const unsigned long rates[]={0,19200000,24000000,24576000,26000000};
 for(unsigned i=0;i<sizeof(rates)/sizeof(rates[0]);i++) {
  clock_value.rate=rates[i];
  assert(check_rear(&client,&rear)==((rates[i]==24000000 || rates[i]==24576000) ? 0 : -EINVAL));
  if (rates[i]==24000000 || rates[i]==24576000) {
   assert(rear.num_modes==(rates[i]==24576000 ? 1u : 2u));
   assert(rear.num_link_freqs==rear.num_modes);
  }
  assert(check_wide(&client.dev,&wide)==(rates[i]==24576000 ? 0 : -EINVAL));
 }
 fail_clock=true;assert(check_rear(&client,&rear)==-EIO);assert(check_wide(&client.dev,&wide)==-EIO);
 puts("Sixteen camera clock and mode cases passed.");
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-camera-clock-') as td:
 p=Path(td);(p/'test.c').write_text(code)
 subprocess.run(['clang','-std=c11','-Wall','-Wextra','-Werror','-O2',str(p/'test.c'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
