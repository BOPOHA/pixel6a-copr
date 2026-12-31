#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test offline Wi-Fi system-sleep callbacks without hardware access."""
from pathlib import Path
import re
import subprocess
import tempfile

source = Path('drivers/net/wireless/broadcom/bcmdhd4389/dhd_pcie_linux.c').read_text()
callbacks = []
for name in ('suspend', 'resume'):
    match = re.search(r'static int dhdpcie_pci_' + name + r'\(struct device \*dev\)\n\{.*?\n\}', source, re.S)
    assert match
    callbacks.append(match[0])
program = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#define TRUE true
#define FALSE false
#define IS_ENABLED(x) (x)
#define DHD_ERROR(args) ((void)0)
#define DHD_GENERAL_LOCK(dhd, flags) ((void)(flags))
#define DHD_GENERAL_UNLOCK(dhd, flags) ((void)(flags))
#define DHD_BUS_BUSY_CHECK_IDLE(dhd) true
#define DHD_BUS_BUSY_SET_SUSPEND_IN_PROGRESS(dhd) ((void)0)
#define DHD_BUS_BUSY_CLEAR_SUSPEND_IN_PROGRESS(dhd) ((void)0)
#define DHD_BUS_BUSY_SET_RESUME_IN_PROGRESS(dhd) ((void)0)
#define DHD_BUS_BUSY_CLEAR_RESUME_IN_PROGRESS(dhd) ((void)0)
#define DHD_BUS_BUSY_SUSPEND_IN_PROGRESS 1
#define EBUSY 16
typedef unsigned int uint;
struct dhd { bool dongle_reset; unsigned int dhd_bus_busy_state; };
typedef struct { struct dhd *dhd; } dhd_bus_t;
typedef struct { dhd_bus_t *bus; bool s2idle_d0, s2idle_off; } dhdpcie_info_t;
struct device { dhdpcie_info_t *data; };
struct pci_dev { struct device dev; };
static int pm_suspend_target_state;
enum { PM_SUSPEND_TO_IDLE = 1, PM_SUSPEND_MEM = 2 };
static bool link;
static unsigned int suspend_calls, resume_calls;
static bool dhd_plat_pcie_link_an(void) { return link; }
static struct pci_dev *to_pci_dev(struct device *dev) { return (struct pci_dev *)dev; }
static dhdpcie_info_t *pci_get_drvdata(struct pci_dev *pdev) { return pdev->dev.data; }
static int dhd_os_busbusy_wait_bitmask(struct dhd *dhd, uint *state, uint mask, uint value)
{ (void)dhd; (void)state; (void)mask; (void)value; return 2; }
static void dhd_os_busbusy_wake(struct dhd *dhd) { (void)dhd; }
static int dhdpcie_set_suspend_resume(dhd_bus_t *bus, bool suspend)
{ (void)bus; if (suspend) suspend_calls++; else resume_calls++; return 0; }
''' + '\n'.join(callbacks) + r'''
int main(void)
{
    struct dhd dhd = {0};
    dhd_bus_t bus = {.dhd=&dhd};
    dhdpcie_info_t info = {.bus=&bus};
    struct pci_dev dev = {.dev={.data=&info}};
    assert(dhdpcie_pci_suspend(&(struct device){0}) == 0);
    assert(dhdpcie_pci_resume(&(struct device){0}) == 0);
    for (int mode=1; mode<=2; mode++) {
        for (int online=0; online<=1; online++) {
            for (int reset=0; reset<=1; reset++) {
                unsigned int before_s = suspend_calls, before_r = resume_calls;
                bool skipped = CONFIG_PCIE_GS101 && mode == PM_SUSPEND_TO_IDLE && !online;
                pm_suspend_target_state = mode;
                link = online;
                dhd.dongle_reset = reset;
                info.s2idle_d0 = true;
                assert(dhdpcie_pci_suspend(&dev.dev) == 0);
                assert(info.s2idle_off == skipped);
                if (skipped) assert(!info.s2idle_d0);
                /* A link change must not lose the saved sleep state. */
                link = !online;
                assert(dhdpcie_pci_resume(&dev.dev) == 0);
                assert(!info.s2idle_off);
                assert(suspend_calls - before_s == (!skipped && !reset));
                assert(resume_calls - before_r == (!skipped && !reset));
            }
        }
    }
    puts("Wi-Fi callback state tests passed.");
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-wifi-test-') as tmp:
    c = Path(tmp)/'test.c'
    c.write_text(program)
    for gs101 in (0,1):
        binary=Path(tmp)/('test-'+str(gs101))
        subprocess.run(['/usr/bin/clang','-Wall','-Wextra','-Werror','-DCONFIG_PCIE_GS101='+str(gs101),str(c),'-o',str(binary)],check=True)
        subprocess.run([str(binary)],check=True)
