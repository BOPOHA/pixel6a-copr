#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test modem sleep, power work completion, and late wake requests."""
import re
import subprocess
import tempfile
from pathlib import Path

source = Path('cpif/modem_ctrl_s5100.c').read_text()
functions = []
for name in ('suspend_noirq_cp', 'suspend_cp', 'resume_cp'):
    match = re.search(r'static int ' + name + r'\(struct modem_ctl \*mc\)\n\{.*?\n\}',
                      source, re.S)
    if match is None:
        raise SystemExit('The modem sleep function is missing.')
    functions.append(match[0])
program = r'''
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <errno.h>
#define IS_ENABLED(option) 0
#define READ_ONCE(value) (value)
#define msecs_to_jiffies(value) (value)
#define time_before(a, b) ((long)((a) - (b)) < 0)
#define spin_lock_irqsave(lock, flags) do { (void)(lock); (flags) = 0; } while (0)
#define spin_unlock_irqrestore(lock, flags) do { (void)(lock); (void)(flags); } while (0)
#define jiffies_to_msecs(value) ((unsigned int)(value))
typedef unsigned long long u64;
static void mif_info(const char *format, ...) { (void)format; }
struct work_struct { int busy; };
static int mutex_trylock(int *lock) { if (*lock) return 0; *lock=1; return 1; }
static void mutex_unlock(int *lock) { assert(*lock==1); *lock=0; }
static int work_busy(struct work_struct *work) { return work->busy; }
enum { CP_GPIO_CP2AP_WAKEUP, CP_GPIO_AP2CP_AP_ACTIVE, CP_GPIO_AP2CP_WAKEUP };
struct gpio { int value; };
struct modem_ctl {
    bool online;
    bool pcie_powered_on;
    bool pcie_pm_suspended;
    int pcie_pm_lock;
    int pcie_onoff_lock;
    struct work_struct wakeup_work, suspend_work;
    bool reserve_doorbell_int;
    struct gpio cp_gpio[3];
};
static unsigned long jiffies;
static u64 ktime_get_boottime_ns(void) { return (u64)jiffies * 1000000; }
static struct modem_ctl *worker;
static bool busy, delayed_poweroff, late_request;
static unsigned int waits, clock_updates, affinity_updates;
static bool cp_online(struct modem_ctl *mc) { return mc->online; }
static int mif_gpio_get_value(struct gpio *gpio, bool log)
{ (void)log; return gpio->value; }
static void mif_gpio_set_value(struct gpio *gpio, int value, int delay)
{ (void)delay; gpio->value = value; }
static void modem_ctrl_set_kerneltime(struct modem_ctl *mc)
{ (void)mc; clock_updates++; }
static void s5100_set_pcie_irq_affinity(struct modem_ctl *mc)
{ (void)mc; affinity_updates++; }
static void usleep_range(unsigned int low, unsigned int high)
{
    assert(low == 1000 && high == 2000);
    assert(!worker->pcie_pm_suspended);
    assert(worker->cp_gpio[CP_GPIO_AP2CP_AP_ACTIVE].value == 0);
    waits++;
    jiffies += 2;
    if (late_request) {
        if (jiffies == 16) {
            worker->cp_gpio[CP_GPIO_CP2AP_WAKEUP].value = 1;
            worker->pcie_powered_on = true;
            worker->wakeup_work.busy = 1;
        }
        if (jiffies == 40) {
            worker->cp_gpio[CP_GPIO_CP2AP_WAKEUP].value = 0;
            worker->pcie_powered_on = false;
            worker->wakeup_work.busy = 0;
        }
    } else if (delayed_poweroff) {
        worker->pcie_onoff_lock=0;
        if (waits==2) worker->suspend_work.busy=0;
    } else if (!busy) {
        worker->cp_gpio[CP_GPIO_CP2AP_WAKEUP].value = 0;
        worker->pcie_powered_on = false;
    }
}
''' + '\n'.join(functions) + r'''
int main(void)
{
    struct modem_ctl mc = { .online = true, .pcie_powered_on = true,
        .cp_gpio = {{1}, {1}} };
    worker = &mc;
    assert(suspend_cp(&mc) == 0);
    assert(waits == 15 && jiffies == 30 && clock_updates == 1);
    assert(mc.pcie_pm_suspended && !mc.pcie_powered_on);
    assert(suspend_noirq_cp(&mc) == 0);
    mc.cp_gpio[CP_GPIO_CP2AP_WAKEUP].value = 1;
    assert(suspend_noirq_cp(&mc) == -EBUSY);
    mc.cp_gpio[CP_GPIO_CP2AP_WAKEUP].value = 0;
    mc.cp_gpio[CP_GPIO_AP2CP_WAKEUP].value = 1;
    assert(suspend_noirq_cp(&mc) == -EBUSY);
    mc.cp_gpio[CP_GPIO_AP2CP_WAKEUP].value = 0;
    mc.reserve_doorbell_int = true;
    assert(suspend_noirq_cp(&mc) == -EBUSY);
    mc.reserve_doorbell_int = false;
    assert(suspend_noirq_cp(&mc) == 0);
    assert(resume_cp(&mc) == 0);
    assert(mc.cp_gpio[CP_GPIO_AP2CP_AP_ACTIVE].value == 1);
    assert(affinity_updates == 1 && clock_updates == 2);

    mc = (struct modem_ctl){ .online = true, .pcie_powered_on = true,
        .cp_gpio = {{1}, {1}} };
    waits = 0;
    jiffies = 0;
    busy = true;
    assert(suspend_cp(&mc) == -EBUSY);
    assert(waits == 500 && jiffies == 1000);
    assert(!mc.pcie_pm_suspended && mc.pcie_powered_on);
    assert(mc.cp_gpio[CP_GPIO_CP2AP_WAKEUP].value == 1);
    assert(mc.cp_gpio[CP_GPIO_AP2CP_AP_ACTIVE].value == 1);

    mc = (struct modem_ctl){ .online = true, .pcie_onoff_lock=1,
        .suspend_work={1}, .cp_gpio={{0},{1}} };
    waits=0; jiffies=0; busy=false; delayed_poweroff=true;
    assert(suspend_cp(&mc)==0);
    assert(waits==16 && jiffies==32 && !mc.pcie_onoff_lock && !mc.suspend_work.busy);
    assert(mc.pcie_pm_suspended);
    delayed_poweroff=false;

    mc = (struct modem_ctl){ .online=true, .pcie_onoff_lock=1,
        .cp_gpio={{0},{1}} };
    waits=0; jiffies=0; busy=true;
    assert(suspend_cp(&mc)==-EBUSY);
    assert(waits==500 && jiffies==1000 && !mc.pcie_pm_suspended && mc.pcie_onoff_lock==1);
    assert(mc.cp_gpio[CP_GPIO_AP2CP_AP_ACTIVE].value==1);

    for (int pending = 0; pending < 2; pending++) {
        mc = (struct modem_ctl){ .online=true, .cp_gpio={{0},{1},{0}} };
        mc.cp_gpio[CP_GPIO_AP2CP_WAKEUP].value = pending == 0;
        mc.reserve_doorbell_int = pending == 1;
        waits=0; jiffies=0; busy=false;
        assert(suspend_cp(&mc)==-EBUSY);
        assert(waits==500 && jiffies==1000 && !mc.pcie_pm_suspended);
        assert(mc.cp_gpio[CP_GPIO_AP2CP_AP_ACTIVE].value==1);
        assert(mc.cp_gpio[CP_GPIO_AP2CP_WAKEUP].value==(pending==0));
        assert(mc.reserve_doorbell_int==(pending==1));
    }

    mc = (struct modem_ctl){ .online=true, .cp_gpio={{0},{1},{0}} };
    waits=0; jiffies=0; busy=false; late_request=true;
    assert(suspend_cp(&mc)==0);
    assert(waits==34 && jiffies==68 && mc.pcie_pm_suspended);
    assert(!mc.pcie_powered_on && !mc.wakeup_work.busy);
    assert(!mc.cp_gpio[CP_GPIO_CP2AP_WAKEUP].value);
    late_request=false;

    mc = (struct modem_ctl){ .cp_gpio = {{1}, {1}} };
    waits = 0;
    assert(suspend_cp(&mc) == 0 && suspend_noirq_cp(&mc) == 0);
    assert(waits == 0 && !mc.pcie_pm_suspended);
    assert(mc.cp_gpio[CP_GPIO_AP2CP_AP_ACTIVE].value == 1);
    assert(suspend_cp(NULL) == 0 && suspend_noirq_cp(NULL) == 0);
    return 0;
}
'''
with tempfile.TemporaryDirectory() as temporary:
    binary = str(Path(temporary) / 'sleep')
    subprocess.run(['clang', '-std=c11', '-Wall', '-Wextra', '-Werror',
                    '-UNDEBUG', '-x', 'c', '-', '-o', binary],
                   input=program, text=True, check=True)
    subprocess.run([binary], check=True)
print('Modem sleep, power work, and wake request tests passed.')
