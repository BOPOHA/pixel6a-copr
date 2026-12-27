#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test root-port clock balance, access errors, and transition guards."""
import re
import subprocess
import tempfile
from pathlib import Path

source = Path('drivers/pci/controller/dwc/pixel6a-vendor/pcie-gs101-exynos.c').read_text()
functions = []
for kind, name in (('bool', 'gs101_pcie_modem_config_idle'),
                   ('int', 'gs101_pcie_own_read'),
                   ('int', 'gs101_pcie_own_write')):
    match = re.search(r'static ' + kind + ' ' + name + r'\(.*?\n\{.*?\n\}',
                      source, re.S)
    if match is None:
        raise SystemExit('The root-port configuration function is missing.')
    functions.append(match[0])
program = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
typedef uint32_t u32;
enum { GS101_PCIE_AUS, GS101_PCIE_AN, PM_SUSPEND_ON = 0, PM_SUSPEND_TO_IDLE = 2,
       PCIBIOS_DEVICE_NOT_FOUND = 0x86 };
#define dev_dbg(...) ((void)0)
#define to_dw_pcie_from_pp(data) (data)
#define to_gs101_pcie(data) (data)
#define PCI_SET_ERROR_RESPONSE(value) (*(value) = UINT32_MAX)
static bool locked, fail_clock;
static unsigned int enables, disables, reads, writes, clock_refs;
static u32 hardware_value = 0x1234144d;
#define raw_spin_lock_irqsave(lock, flags) do { (void)(lock); (flags)=0; assert(!locked); locked=true; } while (0)
#define raw_spin_unlock_irqrestore(lock, flags) do { (void)(lock); (void)(flags); assert(locked); locked=false; } while (0)
struct channel { bool modem; };
struct gs101_pcie {
    struct channel *k;
    bool schienen, powered;
    int state, cfg_lock, num_clks;
    void *clks;
};
struct pci_bus { void *sysdata; };
static int pm_suspend_target_state;
static int clk_bulk_enable(int count, void *clks)
{
    (void)count; (void)clks; assert(locked); enables++;
    if (fail_clock) return -1;
    clock_refs++; return 0;
}
static void clk_bulk_disable(int count, void *clks)
{
    (void)count; (void)clks; assert(locked && clock_refs); disables++; clock_refs--;
}
static int pci_generic_config_read(struct pci_bus *bus, unsigned int devfn,
                                   int where, int size, u32 *val)
{
    (void)bus; (void)devfn; (void)where; (void)size;
    assert(locked && clock_refs); reads++; *val = hardware_value; return 0;
}
static int pci_generic_config_write(struct pci_bus *bus, unsigned int devfn,
                                    int where, int size, u32 val)
{
    (void)bus; (void)devfn; (void)where; (void)size;
    assert(locked && clock_refs); writes++; hardware_value = val; return 0;
}
''' + '\n'.join(functions) + r'''
int main(void)
{
    struct channel channel = {.modem=true};
    struct gs101_pcie p = {.k=&channel, .schienen=true, .state=GS101_PCIE_AUS};
    struct pci_bus bus = {.sysdata=&p};
    u32 value;
    pm_suspend_target_state = PM_SUSPEND_TO_IDLE;
    assert(gs101_pcie_own_read(&bus, 0, 0, 4, &value) == 0);
    assert(value == 0x1234144d && enables == 1 && disables == 1 && reads == 1);
    assert(!clock_refs && !p.powered && p.state == GS101_PCIE_AUS);
    assert(gs101_pcie_own_write(&bus, 0, 4, 4, 0x12345678) == 0);
    assert(hardware_value == 0x12345678 && writes == 1 && !clock_refs);
    fail_clock = true;
    assert(gs101_pcie_own_read(&bus, 0, 0, 4, &value) == PCIBIOS_DEVICE_NOT_FOUND);
    assert(value == UINT32_MAX && reads == 1 && !clock_refs);
    fail_clock = false;
    pm_suspend_target_state = PM_SUSPEND_ON;
    assert(gs101_pcie_own_read(&bus, 0, 0, 4, &value) == 0);
    assert(value == hardware_value && !clock_refs);
    unsigned int previous_enables = enables;
    p.powered = true;
    assert(gs101_pcie_own_read(&bus, 0, 0, 4, &value) == PCIBIOS_DEVICE_NOT_FOUND);
    assert(enables == previous_enables);
    p.powered = false;
    channel.modem = false;
    assert(gs101_pcie_own_read(&bus, 0, 0, 4, &value) == PCIBIOS_DEVICE_NOT_FOUND);
    assert(enables == previous_enables);
    channel.modem = true;
    pm_suspend_target_state = 3;
    assert(gs101_pcie_own_read(&bus, 0, 0, 4, &value) == PCIBIOS_DEVICE_NOT_FOUND);
    assert(enables == previous_enables);
    p.state = GS101_PCIE_AN;
    clock_refs = 1;
    assert(gs101_pcie_own_read(&bus, 0, 0, 4, &value) == 0);
    assert(clock_refs == 1 && enables == previous_enables && reads == 3);
    assert(!locked);
    return 0;
}
'''
with tempfile.TemporaryDirectory() as temporary:
    binary = str(Path(temporary) / 'pcie-power')
    subprocess.run(['clang', '-std=c11', '-Wall', '-Wextra', '-Werror',
                    '-UNDEBUG', '-x', 'c', '-', '-o', binary],
                   input=program, text=True, check=True)
    subprocess.run([binary], check=True)
print('Root-port clock and transition tests passed.')
