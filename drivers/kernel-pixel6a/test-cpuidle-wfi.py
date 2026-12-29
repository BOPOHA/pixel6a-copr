#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check the actual sleep callbacks with success and failure returns."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

root = Path(sys.argv[1])
psci = (root / 'drivers/cpuidle/cpuidle-psci.c').read_text()
core = (root / 'drivers/cpuidle/cpuidle.c').read_text()
functions = []
for name, source in (('psci_enter_s2idle_state', psci),
                     ('enter_s2idle_proper', core)):
    match = re.search(r'static [^\n]+ ' + name + r'\([^;{]*\)\n\{.*?\n\}', source, re.S)
    assert match, name
    functions.append(match[0])
selection = re.search(r'\tif \(of_machine_is_compatible\("google,gs101"\)\) \{.*?\n\t\}', psci, re.S)
assert selection
prefix = r'''
#include <assert.h>
#include <stdbool.h>
#include <string.h>
#define __cpuidle
#define noinstr
#define CPUIDLE_FLAG_RCU_IDLE 1
typedef long long ktime_t;
struct cpuidle_device;
struct cpuidle_driver;
typedef int (*callback)(struct cpuidle_device *, struct cpuidle_driver *, int);
struct cpuidle_state {unsigned flags; callback enter, enter_s2idle;};
struct cpuidle_driver {int state_count; struct cpuidle_state states[3];};
struct usage {unsigned rejected, s2idle_usage; long long s2idle_time;};
struct cpuidle_device {struct usage states_usage[3];};
static int result, entries, waits, context, frozen, annotations, critical;
static bool gs101;
static long long clock_value;
static int psci_enter_idle_state(struct cpuidle_device *dev, struct cpuidle_driver *drv, int idx) {
    (void)dev; (void)drv; assert(idx == 1); entries++; return result;
}
static int domain_entry(struct cpuidle_device *dev, struct cpuidle_driver *drv, int idx) {
    (void)dev; (void)drv; return idx;
}
static void ct_cpuidle_enter(void) {context++;}
static void ct_cpuidle_exit(void) {assert(context > 0); context--;}
static void cpu_do_idle(void) {assert(context > 0); waits++;}
static void instrumentation_begin(void) {annotations++;}
static void instrumentation_end(void) {assert(annotations > 0); annotations--;}
static void tick_freeze(void) {assert(!frozen); frozen++;}
static void tick_unfreeze(void) {assert(frozen == 1); frozen--;}
static void stop_critical_timings(void) {assert(!critical); critical++;}
static void start_critical_timings(void) {assert(critical == 1); critical--;}
static long long local_clock_noinstr(void) {clock_value += 1000000; return clock_value;}
static ktime_t ns_to_ktime(long long value) {return value;}
static long long ktime_us_delta(ktime_t end, ktime_t start) {return (end - start) / 1000;}
static bool irqs_disabled(void) {return true;}
#define WARN_ON_ONCE(condition) (condition)
static void raw_local_irq_disable(void) {assert(false);}
static bool of_machine_is_compatible(const char *name) {assert(!strcmp(name, "google,gs101")); return gs101;}
'''
suffix = r'''
static void select_callback(struct cpuidle_driver *drv) {
    int i;
SELECTION
}
int main(void) {
    struct cpuidle_driver drv = {.state_count = 3};
    struct cpuidle_device dev;
    for (int machine = 0; machine < 2; machine++) {
        gs101 = machine;
        drv.states[0].enter_s2idle = psci_enter_idle_state;
        drv.states[1].enter = psci_enter_idle_state;
        drv.states[1].enter_s2idle = psci_enter_idle_state;
        drv.states[2].enter_s2idle = domain_entry;
        select_callback(&drv);
        assert(drv.states[0].enter_s2idle == psci_enter_idle_state);
        assert(drv.states[1].enter == psci_enter_idle_state);
        assert(drv.states[1].enter_s2idle == (machine ? psci_enter_s2idle_state : psci_enter_idle_state));
        assert(drv.states[2].enter_s2idle == domain_entry);
    }
    const int outcomes[] = {1, 0, -1, -2, -95};
    for (int rcu = 0; rcu < 2; rcu++) {
        drv.states[1].flags = rcu ? CPUIDLE_FLAG_RCU_IDLE : 0;
        for (unsigned n = 0; n < sizeof(outcomes) / sizeof(outcomes[0]); n++) {
            memset(&dev, 0, sizeof(dev));
            result = outcomes[n];
            entries = waits = 0;
            for (int cycle = 0; cycle < 100; cycle++) {
                enter_s2idle_proper(&drv, &dev, 1);
                assert(!context && !frozen && !annotations && !critical);
            }
            assert(entries == 100);
            assert(waits == (result < 0 ? 100 : 0));
            assert(dev.states_usage[1].rejected == (result < 0 ? 100u : 0u));
            assert(dev.states_usage[1].s2idle_usage == (result < 0 ? 0u : 100u));
            assert(dev.states_usage[1].s2idle_time == (result < 0 ? 0 : 100000));
        }
    }
    return 0;
}
'''.replace('SELECTION', selection[0])
with tempfile.TemporaryDirectory(prefix='pixel6a-cpuidle-wfi-') as directory:
    binary = str(Path(directory) / 'test')
    subprocess.run(['clang', '-Wall', '-Wextra', '-Werror', '-x', 'c', '-', '-o', binary],
                   input=prefix + '\n'.join(functions) + suffix, text=True, check=True)
    subprocess.run([binary], check=True)
print('Sleep callback success, failure, WFI wait, counters, context balance, and GS101 selection checks pass.')
