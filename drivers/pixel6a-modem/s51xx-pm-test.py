#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Test modem PCI sleep without changes to physical power state."""
import re
import subprocess
import tempfile
from pathlib import Path

source = Path('cpif/s51xx_pcie.c').read_text()
functions = []
for name in ('s51xx_pcie_system_suspend', 's51xx_pcie_system_suspend_noirq',
             's51xx_pcie_system_resume_noirq'):
    match = re.search(r'static int ' + name + r'\(struct device \*dev\)\n\{.*?\n\}', source, re.S)
    assert match, name
    functions.append(match[0])
assert '.driver.pm = &s51xx_pcie_pm_ops,' in source
program = r'''
#include <assert.h>
#include <stdbool.h>
#include <errno.h>
enum { PM_SUSPEND_TO_IDLE=1, PM_SUSPEND_MEM=3 };
static int pm_suspend_target_state;
struct device { int unused; };
struct s51xx_pcie { void *pci_saved_configs; };
struct pci_dev {
    struct device dev;
    struct s51xx_pcie *private;
    bool state_saved, skip_bus_pm;
    int current_state;
};
static struct pci_dev *to_pci_dev(struct device *d) { return (struct pci_dev *)d; }
static struct s51xx_pcie *pci_get_drvdata(struct pci_dev *p) { return p->private; }
''' + '\n'.join(functions) + r'''
int main(void)
{
    int backup=7;
    struct s51xx_pcie p={.pci_saved_configs=&backup};
    struct pci_dev d={.private=&p,.current_state=3};
    pm_suspend_target_state=PM_SUSPEND_MEM;
    assert(s51xx_pcie_system_suspend(&d.dev)==-EOPNOTSUPP);
    assert(!d.state_saved && !d.skip_bus_pm && d.current_state==3);
    pm_suspend_target_state=PM_SUSPEND_TO_IDLE;
    assert(s51xx_pcie_system_suspend(&d.dev)==0);
    p.pci_saved_configs=0;
    assert(s51xx_pcie_system_suspend_noirq(&d.dev)==-EBUSY);
    assert(!d.state_saved && !d.skip_bus_pm && d.current_state==3);
    p.pci_saved_configs=&backup;
    assert(s51xx_pcie_system_suspend_noirq(&d.dev)==0);
    assert(d.state_saved && d.skip_bus_pm && d.current_state==3);
    assert(p.pci_saved_configs==&backup && backup==7);
    assert(s51xx_pcie_system_resume_noirq(&d.dev)==0);
    assert(!d.state_saved && d.current_state==3);
    assert(p.pci_saved_configs==&backup && backup==7);
    return 0;
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-pci-pm-') as work:
    binary = str(Path(work) / 'pci-pm-check')
    subprocess.run(['clang', '-std=c11', '-Wall', '-Wextra', '-Werror',
                    '-Wno-unused-parameter', '-x', 'c', '-', '-o', binary],
                   input=program, text=True, check=True)
    subprocess.run([binary], check=True)
print('Modem PCI sleep, saved state, and physical power-state checks passed.')
