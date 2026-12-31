#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check GS101 CPU preparation across sleep, wake, reboot, and hotplug."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

source = (Path(sys.argv[1]) / 'drivers/soc/samsung/exynos-pmu.c').read_text()
names = ('gs101_cpu_pmu_online', 'gs101_cpu_pmu_offline',
         'exynos_cpupm_suspend_noirq', 'exynos_cpupm_resume_noirq')
functions = []
for name in names:
    match = re.search(r'static int ' + name + r'\([^;{]*\)\n\{.*?\n\}', source, re.S)
    assert match, name
    functions.append(match[0])

prefix = r'''
#include <assert.h>
#include <stdbool.h>
struct device {int unused;};
struct context {
    bool sys_insuspend, sys_inreboot;
    unsigned long in_cpuhp[1];
    int cpupm_lock;
};
static struct context state;
static struct context *pmu_context = &state;
enum {PM_SUSPEND_TO_IDLE = 1, PM_SUSPEND_STANDBY = 2, PM_SUSPEND_MEM = 3};
enum {NOTIFY_OK = 1, NOTIFY_BAD = 2};
static int pm_suspend_target_state, offline, online;
static void raw_spin_lock(int *lock) {assert(!*lock); *lock = 1;}
static void raw_spin_unlock(int *lock) {assert(*lock == 1); *lock = 0;}
static int smp_processor_id(void) {return 3;}
static bool test_bit(int bit, unsigned long *bits) {return (*bits >> bit) & 1;}
static int __gs101_cpu_pmu_online(int cpu) {
    assert(cpu == 3 && state.cpupm_lock == 1); online++; return 0;
}
static int __gs101_cpu_pmu_offline(int cpu) {
    assert(cpu == 3 && state.cpupm_lock == 1); offline++; return 0;
}
'''
suffix = r'''
int main(void) {
    for (int target = 1; target <= 3; target++) {
        pm_suspend_target_state = target;
        for (int cycle = 0; cycle < 100; cycle++) {
            offline = online = 0;
            assert(!exynos_cpupm_suspend_noirq(0));
            assert(state.sys_insuspend == (target != PM_SUSPEND_TO_IDLE));
            assert(gs101_cpu_pmu_offline() == NOTIFY_OK);
            assert(offline == (target == PM_SUSPEND_TO_IDLE));
            assert(gs101_cpu_pmu_online() == NOTIFY_OK && online == 1);
            assert(!exynos_cpupm_resume_noirq(0));
            assert(!state.sys_insuspend && !state.cpupm_lock);
        }
    }
    offline = online = 0;
    state.sys_inreboot = true;
    assert(gs101_cpu_pmu_offline() == NOTIFY_OK && !offline);
    assert(gs101_cpu_pmu_online() == NOTIFY_OK && !online);
    state.sys_inreboot = false;
    state.in_cpuhp[0] = 1UL << 3;
    assert(gs101_cpu_pmu_offline() == NOTIFY_BAD && !offline);
    state.in_cpuhp[0] = 0;
    assert(gs101_cpu_pmu_offline() == NOTIFY_OK && offline == 1);
    assert(gs101_cpu_pmu_online() == NOTIFY_OK && online == 1);
    assert(!state.cpupm_lock);
    return 0;
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-cpu-preparation-') as directory:
    binary = str(Path(directory) / 'test')
    subprocess.run(['clang', '-Wall', '-Wextra', '-Werror', '-Wno-unused-parameter', '-x', 'c', '-', '-o', binary],
                   input=prefix + '\n'.join(functions) + suffix, text=True, check=True)
    subprocess.run([binary], check=True)
print('CPU preparation, sleep selection, wake, reboot, hotplug, and lock checks pass.')
