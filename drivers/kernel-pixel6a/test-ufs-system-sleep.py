#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Test GS101 system sleep mode and runtime idle selection."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(sys.argv[1])
source = (root / 'drivers/ufs/host/ufs-exynos.c').read_text()
function = re.search(r'static int gs101_ufs_drv_init\(struct exynos_ufs \*ufs\)\n\{.*?\n\}', source, re.S)
assert function, 'The GS101 initialization function is absent.'
program = r'''
#include <assert.h>
#define UFS_PM_LVL_5 5
#define UFSHCD_CAP_WB_EN 1
#define UFSHCD_CAP_CLK_GATING 2
#define UFSHCD_CAP_HIBERN8_WITH_CLK_GATING 4
#define HCI_IOP_ACG_DISABLE 8
#define HCI_IOP_ACG_DISABLE_EN 16
typedef unsigned int u32;
struct ufs_hba { int spm_lvl, rpm_lvl; u32 caps; };
struct exynos_ufs { struct ufs_hba *hba; u32 acg; };
static u32 hci_readl(struct exynos_ufs *u, int reg)
{ assert(reg==HCI_IOP_ACG_DISABLE); return u->acg; }
static void hci_writel(struct exynos_ufs *u, u32 value, int reg)
{ assert(reg==HCI_IOP_ACG_DISABLE); u->acg=value; }
static int shareability_result;
static int exynos_ufs_shareability(struct exynos_ufs *u)
{ (void)u; return shareability_result; }
''' + function[0] + r'''
int main(void)
{
    for (int error=0; error<2; error++) {
        struct ufs_hba h={.spm_lvl=3,.rpm_lvl=3,.caps=128};
        struct exynos_ufs u={.hba=&h,.acg=HCI_IOP_ACG_DISABLE_EN|64};
        shareability_result=error ? -5 : 0;
        assert(gs101_ufs_drv_init(&u)==shareability_result);
        assert(h.spm_lvl==UFS_PM_LVL_5 && h.rpm_lvl==3);
        assert(h.caps==(128|UFSHCD_CAP_WB_EN|UFSHCD_CAP_CLK_GATING|
                      UFSHCD_CAP_HIBERN8_WITH_CLK_GATING));
        assert(u.acg==64);
    }
    return 0;
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-system-sleep-') as work:
    binary = str(Path(work) / 'system-sleep-check')
    subprocess.run(['clang', '-std=c11', '-Wall', '-Wextra', '-Werror',
                    '-x', 'c', '-', '-o', binary], input=program, text=True, check=True)
    subprocess.run([binary], check=True)
print('GS101 system sleep, runtime idle, and initialization checks passed.')
