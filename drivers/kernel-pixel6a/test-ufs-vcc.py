#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Test the UFS core supply delay with the GS101 quirk."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(sys.argv[1])
host = (root / 'drivers/ufs/host/ufs-exynos.c').read_text()
driver = re.search(r'static const struct exynos_ufs_drv_data gs101_ufs_drvs = \{.*?\n\};', host, re.S)
assert driver and 'UFSHCD_QUIRK_VCC_ON_DELAY' in driver[0]
assert host.count('UFSHCD_QUIRK_VCC_ON_DELAY') == 1
source = (root / 'drivers/ufs/core/ufshcd.c').read_text()
function = re.search(r'static int ufshcd_vreg_set_hpm\(struct ufs_hba \*hba\)\n\{.*?\n\}', source, re.S)
assert function, 'The UFS supply function is absent.'
program = r'''
#include <assert.h>
#include <stdbool.h>
#include <errno.h>
#define UFSHCD_QUIRK_VCC_ON_DELAY 1
struct ufs_vreg { bool always_on; };
struct ufs_hba {
    void *dev;
    int quirks, power, link;
    struct { bool is_lu_power_on_wp; } dev_info;
    struct { struct ufs_vreg *vcc, *vccq, *vccq2; } vreg_info;
};
static unsigned int delays, toggles, setup;
static int failure;
static bool ufshcd_is_ufs_dev_poweroff(struct ufs_hba *h) { return h->power==2; }
static bool ufshcd_is_ufs_dev_active(struct ufs_hba *h) { return h->power==0; }
static bool ufshcd_is_link_off(struct ufs_hba *h) { return h->link==2; }
static bool ufshcd_is_link_active(struct ufs_hba *h) { return h->link==0; }
static int ufshcd_setup_vreg(struct ufs_hba *h, bool enable)
{ (void)h; assert(enable); setup++; return failure==1 ? -EIO : 0; }
static int ufshcd_config_vreg_hpm(struct ufs_hba *h, struct ufs_vreg *v)
{
    return (failure==2 && v==h->vreg_info.vccq) ||
        (failure==3 && v==h->vreg_info.vccq2) ? -EIO : 0;
}
static void ufshcd_config_vreg_lpm(struct ufs_hba *h, struct ufs_vreg *v)
{ (void)h; (void)v; }
static int ufshcd_toggle_vreg(void *dev, struct ufs_vreg *v, bool enable)
{ (void)dev; (void)v; toggles++; return enable && failure==4 ? -EIO : 0; }
static void usleep_range(unsigned int low, unsigned int high)
{ assert(low==1000 && high==1100); assert(toggles || setup); delays++; }
''' + function[0] + r'''
int main(void)
{
    struct ufs_vreg vcc={}, vccq={}, vccq2={};
    struct ufs_hba h={.vreg_info={&vcc,&vccq,&vccq2}};
    for (int quirk=0; quirk<2; quirk++)
    for (int always=0; always<2; always++)
    for (int supply=0; supply<2; supply++)
    for (int power=0; power<3; power++)
    for (int link=0; link<3; link++) {
        h.quirks=quirk; h.power=power; h.link=link;
        vcc.always_on=always; h.vreg_info.vcc=supply ? &vcc : 0;
        delays=toggles=setup=0; failure=0;
        assert(ufshcd_vreg_set_hpm(&h)==0);
        assert(delays==(unsigned int)(quirk && !always && supply && power!=0));
        assert(setup==(unsigned int)(power==2 && link==2));
    }
    h.quirks=1; h.vreg_info.vcc=&vcc; vcc.always_on=false;
    for (failure=1; failure<=4; failure++) {
        h.power=failure==1 ? 2 : 1; h.link=failure==1 ? 2 : 1;
        delays=toggles=setup=0;
        assert(ufshcd_vreg_set_hpm(&h)==-EIO && !delays);
    }
    h.power=2; h.link=2; h.dev_info.is_lu_power_on_wp=true;
    failure=0; setup=delays=toggles=0;
    assert(ufshcd_vreg_set_hpm(&h)==0 && !setup && delays==1);
    return 0;
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-vcc-check-') as work:
    binary = str(Path(work) / 'vcc-check')
    subprocess.run(['clang', '-std=c11', '-Wall', '-Wextra', '-Werror',
                    '-x', 'c', '-', '-o', binary], input=program, text=True, check=True)
    subprocess.run([binary], check=True)
print('UFS supply delay, power states, and failure checks passed.')
