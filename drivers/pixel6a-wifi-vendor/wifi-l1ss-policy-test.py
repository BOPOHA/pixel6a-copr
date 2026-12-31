#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test per-channel L1 admission without PCI writes or modem changes."""
from pathlib import Path
import re,subprocess,tempfile
base=Path('drivers/pci/controller/dwc/pixel6a-vendor')
control=(base/'pcie-gs101-exynos.c').read_text()
driver=(base/'pcie-gs101-drv.c').read_text()
policy=re.search(r'bool gs101_pcie_l1ss_schalter\(.*?\n\{.*?\n\}',control,re.S)
selection=re.search(r'static bool gs101_pcie_l1ss_wahl\(.*?\n\{.*?\n\}',driver,re.S)
assert policy and selection
assert 'static bool gs101_pcie_l1ss_wlan_only = true;' in control
assert re.search(r'module_param_named\(l1ss_wlan_only,\s*gs101_pcie_l1ss_wlan_only,\s*bool,\s*0400\)',control)
for source in (control,driver):
    assert not re.search(r'gs101_pcie_l1ss_schalter\(\s*\)',source)
assert control.count('gs101_pcie_l1ss_schalter(p)')==4
assert driver.count('gs101_pcie_l1ss_schalter(p)')==1
program=r'''
#include <assert.h>
#include <stdbool.h>
#define READ_ONCE(v) (v)
static bool gs101_pcie_l1ss, gs101_pcie_l1ss_wlan_only=true;
static unsigned int errors;
#define dev_err(...) ((void)errors++)
struct channel { bool modem; };
struct gs101_pcie { struct channel *k; bool ia_ok; };
'''+policy[0]+'\n'+selection[0]+r'''
int main(void)
{
    struct channel wlan={false}, modem={true};
    struct gs101_pcie w={&wlan,true}, m={&modem,true}, invalid={0,true};
    for (unsigned int sw=0;sw<2;sw++)
        for (unsigned int only=0;only<2;only++) {
            gs101_pcie_l1ss=sw; gs101_pcie_l1ss_wlan_only=only;
            assert(gs101_pcie_l1ss_schalter(&w)==(bool)sw);
            assert(gs101_pcie_l1ss_schalter(&m)==(bool)(sw&&!only));
            assert(!gs101_pcie_l1ss_schalter(0));
            assert(!gs101_pcie_l1ss_schalter(&invalid));
        }
    gs101_pcie_l1ss=true;gs101_pcie_l1ss_wlan_only=true;
    assert(gs101_pcie_l1ss_wahl(&w));
    assert(!gs101_pcie_l1ss_wahl(&m) && !errors);
    w.ia_ok=false;
    assert(!gs101_pcie_l1ss_wahl(&w) && errors==1);
    gs101_pcie_l1ss=false;
    assert(!gs101_pcie_l1ss_wahl(&w) && errors==1);
    gs101_pcie_l1ss=true;gs101_pcie_l1ss_wlan_only=false;
    assert(gs101_pcie_l1ss_wahl(&m));
    m.ia_ok=false;
    assert(!gs101_pcie_l1ss_wahl(&m) && errors==2);
    return 0;
}
'''
with tempfile.TemporaryDirectory() as work:
    binary=str(Path(work)/'l1-policy')
    subprocess.run(['clang','-std=c11','-Wall','-Wextra','-Werror','-UNDEBUG','-x','c','-','-o',binary],input=program,text=True,check=True)
    subprocess.run([binary],check=True)
print('Per-channel L1 admission and I/A rejection tests passed.')
