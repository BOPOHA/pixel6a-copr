#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test the actual Wi-Fi endpoint power and resume callbacks."""
import re
import subprocess
import tempfile
from pathlib import Path

source = Path('drivers/net/wireless/broadcom/bcmdhd4389/dhd_pcie_linux.c').read_text()
functions = []
for declaration in ('static bool dhdpcie_s2idle_d0', 'int dhdpcie_pci_suspend_resume'):
    match = re.search(re.escape(declaration) + r'\(.*?\n\{.*?\n\}', source, re.S)
    if match is None:
        raise SystemExit('The Wi-Fi power callback is missing.')
    functions.append(match[0])
program = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#define TRUE true
#define FALSE false
#define IS_ENABLED(value) (value)
#define DHD_ERROR(args) ((void)0)
#define PCIECTO_ENAB(bus) 0
#define PCIE_ENUM_RESET_WAR_ENAB(revision) 0
#define PCI_CFG_PTM_CTRL 0x150
#define HANG_REASON_PCIE_RC_LINK_UP_FAIL 1
static int pm_suspend_target_state;
enum { PM_SUSPEND_TO_IDLE = 1, PM_SUSPEND_MEM = 2, PCI_D0 = 0, PCI_D3hot = 3 };
struct pci_dev { int current_state; bool state_saved; void *data; };
typedef struct { bool s2idle_d0; } dhdpcie_info_t;
struct dhd { int hang_reason; };
struct si { int buscorerev; };
typedef struct { struct pci_dev *dev; uint32_t ptm_ctrl_reg; void *osh;
                 bool is_linkdown; struct dhd *dhd; struct si *sih; } dhd_bus_t;
static bool s2idle_keep_d0, fail_save;
static unsigned int saves, suspends, resumes, host_suspends, host_resumes;
static dhdpcie_info_t *pci_get_drvdata(struct pci_dev *dev) { return dev->data; }
static int pci_save_state(struct pci_dev *dev)
{
    saves++;
    if (fail_save) return -5;
    dev->state_saved = true;
    return 0;
}
static uint32_t dhdpcie_bus_cfg_read_dword(dhd_bus_t *bus, int reg, int len)
{ (void)bus; (void)reg; (void)len; return 0; }
static void dhdpcie_bus_cfg_write_dword(dhd_bus_t *bus, int reg, int len, uint32_t value)
{ (void)bus; (void)reg; (void)len; (void)value; }
static void dhdpcie_config_save_restore_coherent(dhd_bus_t *bus, bool state)
{ (void)bus; (void)state; }
static void dhdpcie_pme_active(void *osh, bool state) { (void)osh; (void)state; }
static int dhdpcie_suspend_dev(struct pci_dev *dev)
{ suspends++; dev->current_state = PCI_D3hot; return 0; }
static int dhdpcie_resume_dev(struct pci_dev *dev)
{ resumes++; dev->current_state = PCI_D0; return 0; }
static int dhdpcie_suspend_host_dev(dhd_bus_t *bus)
{ (void)bus; host_suspends++; return 0; }
static int dhdpcie_resume_host_dev(dhd_bus_t *bus)
{ (void)bus; host_resumes++; return 0; }
static void dhdpcie_cto_cfg_init(dhd_bus_t *bus, bool state) { (void)bus; (void)state; }
static void dhdpcie_ssreset_dis_enum_rst(dhd_bus_t *bus) { (void)bus; }
static void dhd_os_send_hang_message(struct dhd *dhd) { (void)dhd; }
''' + '\n'.join(functions) + r'''
static void check_normal(dhd_bus_t *bus)
{
    unsigned int before_suspends = suspends, before_resumes = resumes;
    unsigned int before_host_suspends = host_suspends, before_host_resumes = host_resumes;
    assert(dhdpcie_pci_suspend_resume(bus, true) == 0);
    assert(bus->dev->current_state == PCI_D3hot);
    assert(dhdpcie_pci_suspend_resume(bus, false) == 0);
    assert(bus->dev->current_state == PCI_D0);
    assert(suspends == before_suspends + 1 && resumes == before_resumes + 1);
    assert(host_suspends == before_host_suspends + 1 && host_resumes == before_host_resumes + 1);
}
int main(void)
{
    dhdpcie_info_t info = {0}, other_info = {0};
    struct pci_dev dev = {.current_state=PCI_D0, .data=&info};
    struct pci_dev other_dev = {.current_state=PCI_D0, .data=&other_info};
    struct dhd dhd = {0};
    struct si si = {0};
    dhd_bus_t bus = {.dev=&dev, .dhd=&dhd, .sih=&si};
    dhd_bus_t other = {.dev=&other_dev, .dhd=&dhd, .sih=&si};
    pm_suspend_target_state = PM_SUSPEND_TO_IDLE;
    check_normal(&bus);
    assert(!saves && !info.s2idle_d0);
    s2idle_keep_d0 = true;
#if CONFIG_PCIE_GS101
    unsigned int previous_suspends = suspends, previous_resumes = resumes;
    assert(dhdpcie_pci_suspend_resume(&bus, true) == 0);
    assert(saves == 1 && dev.state_saved && dev.current_state == PCI_D0 && info.s2idle_d0);
    assert(!other_info.s2idle_d0);
    assert(suspends == previous_suspends && resumes == previous_resumes);
    s2idle_keep_d0 = false;
    pm_suspend_target_state = PM_SUSPEND_MEM;
    check_normal(&other);
    assert(dhdpcie_pci_suspend_resume(&bus, false) == 0);
    assert(!info.s2idle_d0 && dev.current_state == PCI_D0 && resumes == previous_resumes + 1);
    assert(saves == 1);
    s2idle_keep_d0 = true;
    check_normal(&bus);
    assert(saves == 1 && !info.s2idle_d0);
    pm_suspend_target_state = PM_SUSPEND_TO_IDLE;
    dev.current_state = PCI_D3hot;
    check_normal(&bus);
    assert(saves == 1 && !info.s2idle_d0);
    fail_save = true;
    check_normal(&bus);
    assert(saves == 2 && !info.s2idle_d0);
    fail_save = false;
    for (unsigned int cycle = 0; cycle < 5; cycle++) {
        previous_suspends = suspends; previous_resumes = resumes;
        assert(dhdpcie_pci_suspend_resume(&bus, true) == 0);
        assert(info.s2idle_d0 && dev.current_state == PCI_D0);
        assert(dhdpcie_pci_suspend_resume(&bus, false) == 0);
        assert(!info.s2idle_d0 && dev.current_state == PCI_D0);
        assert(suspends == previous_suspends && resumes == previous_resumes);
    }
    assert(saves == 7);
#else
    check_normal(&bus);
    assert(!saves && !info.s2idle_d0);
    (void)other;
#endif
    dev.data = NULL;
    assert(!dhdpcie_s2idle_d0(&bus, true));
    assert(!dhdpcie_s2idle_d0(&bus, false));
    return 0;
}
'''
with tempfile.TemporaryDirectory() as temporary:
    for gs101 in (0, 1):
        binary = str(Path(temporary) / f'wifi-power-{gs101}')
        subprocess.run(['clang', '-std=c11', '-Wall', '-Wextra', '-Werror',
                        '-UNDEBUG', f'-DCONFIG_PCIE_GS101={gs101}', '-x', 'c', '-',
                        '-o', binary], input=program, text=True, check=True)
        subprocess.run([binary], check=True)
print('Wi-Fi endpoint power and resume tests passed.')
