#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check the compiled camera graph and actual removal error paths."""
from pathlib import Path
import subprocess
import tempfile
root = Path(__file__).parent
blob = root / 'native-stream-test.dtbo'
def fdt(*args):
    return subprocess.check_output(['fdtget', *args], text=True).strip().splitlines()
fragments = fdt('-l', str(blob), '/')
ports = [f'{name}/__overlay__/ports' for name in fragments if name.startswith('fragment@')
         and fdt('-t', 's', str(blob), '/'+name, 'target-path') == ['/soc@0/csis@1a440000']]
assert len(ports) == 1, ports
assert set(fdt('-l', str(blob), '/'+ports[0])) == {'port@0', 'port@4'}
print('The compiled camera graph has one CSI ports node and two sensor links.')
rotations=0
for name in fragments:
    if not name.startswith('fragment@'):
        continue
    target=fdt('-t','s',str(blob),'/'+name,'target-path')[0]
    if target in ('/soc@0/usi@109100c0/i2c@10910000','/soc@0/usi@109000c0/i2c@10900000'):
        sensor='camera@1a' if '10910000' in target else 'camera@10'
        assert fdt('-t','u',str(blob),'/'+name+'/__overlay__/'+sensor,'rotation')==['270']
        rotations+=1
assert rotations==2
print('Front and main compiled rotation metadata is 270 degrees.')
s = root.joinpath('native-graph.h').read_text()
a=s.index('static int native_graph_stop(')
b=s.index('static int native_graph_start(',a)
code=r'''
#include <assert.h>
#include <stdbool.h>
#include <errno.h>
#include <stdio.h>
#include <stdint.h>
struct device {int unused;};
struct i2c_client {struct device dev;};
struct gpio_desc {int unused;};
static struct gpio_desc gpio;
static struct i2c_client clients[2], *held_pmic;
static int adapters[2],control,off,io,held_driver,native_maps[10];
static const unsigned int native_indices[]={0,2};
static const char *const native_resets[]={"front","main"};
static int native_fault,operations,failure;
static unsigned int registered_sensors;
static struct {
 int *control,*off,*io,*adapters[2];struct i2c_client *clients[2];
 int overlays[2],graph,directions[2],values[2];int (*test)(unsigned int);
 bool maps_added,pins_changed,io_enabled,io_checked,driver_registered,notifier_changed;
 bool reset_changed[2];
} native_graph;
#define ARRAY_SIZE(a) (sizeof(a)/sizeof((a)[0]))
#define GPIOD_ASIS 0
#define IS_ERR(value) ((intptr_t)(value)<0)
#define PTR_ERR(value) ((int)(intptr_t)(value))
#define symbol_put(value) ((void)0)
static int step(void) {return ++operations==failure?-EIO:0;}
static int test(unsigned int action) {assert(action==8 || action==3);return step();}
static void i2c_unregister_device(struct i2c_client *client) {assert(!native_graph.notifier_changed);(void)client;}
static void put_device(struct device *dev) {(void)dev;}
static void platform_driver_unregister(int *driver) {assert(driver==&held_driver);assert(!native_graph.clients[0] && !native_graph.clients[1]);}
static int native_finish(void) {return step();}
static int of_overlay_remove(int *overlay) {int ret=step();if(!ret)*overlay=0;return ret;}
static void i2c_put_adapter(int *adapter) {(void)adapter;}
static struct gpio_desc *gpiod_get(struct device *dev,const char *name,int flags) {(void)dev;(void)name;(void)flags;return step()?(void *)(intptr_t)-EIO:&gpio;}
static int gpiod_direction_input(struct gpio_desc *line) {assert(line==&gpio);return step();}
static int gpiod_direction_output(struct gpio_desc *line,int value) {assert(line==&gpio && !value);return step();}
static void gpiod_put(struct gpio_desc *line) {assert(line==&gpio);}
static int regulator_disable(int *reg) {assert(reg==&io);return step();}
static int regulator_is_enabled(int *reg) {assert(reg==&io);return step();}
static void regulator_put(int *reg) {assert(reg==&io);}
static int pinctrl_select_state(int *a,int *b) {assert(a==&control && b==&off);return step();}
static void pinctrl_put(int *a) {assert(a==&control);}
static void pinctrl_unregister_mappings(int *maps) {assert(maps==native_maps);}
''' + s[a:b] + r'''
static void reset(void) {
 operations=failure=native_fault=0;registered_sensors=5;
 native_graph=(typeof(native_graph)){.control=&control,.off=&off,.io=&io,
  .adapters={&adapters[0],&adapters[1]},.clients={&clients[0],&clients[1]},
  .overlays={1,2},.graph=3,.test=test,.maps_added=true,.pins_changed=true,
  .io_enabled=true,.io_checked=true,.driver_registered=true,.notifier_changed=true,
  .reset_changed={true,true}};
}
int main(void) {
 struct device dev={0};struct i2c_client pmic={0};unsigned int tests=0;
 assert(native_indices[0]==0 && native_indices[1]==2);
 reset();assert(!native_graph_stop(&pmic,&dev));assert(!held_pmic);int count=operations;
 assert(!registered_sensors && !native_graph.control && !native_graph.io && !native_graph.graph && !native_graph.test);tests++;
 for(int n=1;n<=count;n++) {
  reset();failure=n;assert(native_graph_stop(&pmic,&dev)==-EIO);
  assert(registered_sensors==5 && native_graph.test && native_graph.control && native_graph.maps_added);
  failure=0;assert(!native_graph_stop(&pmic,&dev));assert(!registered_sensors);tests++;
 }
 reset();native_fault=-EIO;assert(native_graph_stop(&pmic,&dev)==-EIO && operations==0);
 assert(native_graph.clients[0] && native_graph.clients[1] && native_graph.notifier_changed);tests++;
 printf("%u native graph removal and error cases pass.\n",tests);
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-native-graph-') as work:
    path=Path(work)
    path.joinpath('test.c').write_text(code)
    subprocess.run(['clang','-std=gnu11','-Wall','-Wextra','-Werror','-Wno-unused-parameter',str(path/'test.c'),'-o',str(path/'test')],check=True)
    subprocess.run([str(path/'test')],check=True)
