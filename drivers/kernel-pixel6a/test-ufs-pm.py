#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
import re
import subprocess
import sys
import tempfile
from pathlib import Path
root = Path(sys.argv[1])
s = (root / 'drivers/ufs/host/ufs-exynos.c').read_text()
functions=[]
for name in ['gs101_ufs_suspend','exynos_ufs_suspend','exynos_ufs_resume', 'exynos_ufs_post_hibern8','exynos_ufs_ctrl_clkstop']:
    m=re.search(r'static (?:int|void) '+name+r'\([^;{]*\)\n\{.*?\n\}',s,re.S)
    assert m,name
    functions.append(m[0])
p=r'''
#include <assert.h>
#include <stdbool.h>
typedef unsigned int u32;
#define HCI_MISC 180
#define HCI_CLKSTOP_CTRL 176
#define CLK_CTRL_EN_MASK 224
#define CLK_STOP_MASK 31
#define GS101_REFCLKOUT_CTRL_EN 2048
#define EXYNOS_UFS_OPT_GS101_REFCLK_CTRL 512
#define dev_dbg(...) ((void)0)
static u32 registers[256];
#define EXYNOS_UFS_OPT_RETAIN_PHY_HIBERN8 256
#define EXYNOS_UFS_OPT_REINIT_PHY_LINK_OFF 1024
#define HCI_GPIO_OUT 112
#define EXYNOS_UFS_OPT_BROKEN_AUTO_CLK_CTRL 1
enum uic_cmd_dme { UIC_CMD_DME_HIBER_ENTER, UIC_CMD_DME_HIBER_EXIT };
union phy_notify { int ufs_state; };
#define PHY_UFS_HIBERN8_ENTER 3
enum { PRE_CHANGE, POST_CHANGE };
enum ufs_pm_op { SYSTEM };
enum ufs_notify_change_status { UNUSED };
struct exynos_ufs;
struct ufs_hba {void *dev; int link; struct exynos_ufs *variant;};
struct drvdata {int (*suspend)(struct exynos_ufs *);};
struct exynos_ufs {struct ufs_hba *hba; int opts; void *phy; int entry_hibern8_t; struct drvdata *drv_data;};
static unsigned int off,on,resets;
static bool stopped;
static unsigned int notifications;
static int ktime_get(void) {return 1;}
static void phy_notify_state(void *p, union phy_notify state) {(void)p; assert(!stopped && state.ufs_state==PHY_UFS_HIBERN8_ENTER); notifications++;}
static void exynos_ufs_gate_clks(struct exynos_ufs *u) {(void)u; assert(notifications==1); stopped=true;}
static void exynos_ufs_enable_auto_ctrl_hcc(struct exynos_ufs *u) {(void)u; assert(stopped);}
static bool ufshcd_is_link_active(struct ufs_hba *h) {return h->link==0;}
static bool ufshcd_is_link_hibern8(struct ufs_hba *h) {return h->link==1;}
static bool ufshcd_is_link_off(struct ufs_hba *h) {return h->link==2;}
static struct exynos_ufs *ufshcd_get_variant(struct ufs_hba *h) {return h->variant;}
static void hci_writel(struct exynos_ufs *u,int v,int r) {
(void)u; if (r==HCI_GPIO_OUT) {assert(v==0);resets++;} else registers[r]=v;
}
static u32 hci_readl(struct exynos_ufs *u,int r) {(void)u;return registers[r];}
static void phy_power_off(void *p) {(void)p;off++;}
static void phy_power_on(void *p) {(void)p;on++;}
static void exynos_ufs_config_smu(struct exynos_ufs *u) {(void)u;}
static void exynos_ufs_fmp_resume(struct ufs_hba *h) {(void)h;}
'''+ '\n'.join(functions)+r'''
int main(void) {
struct drvdata d={.suspend=gs101_ufs_suspend};
struct exynos_ufs u={.drv_data=&d,.opts=EXYNOS_UFS_OPT_RETAIN_PHY_HIBERN8};
struct ufs_hba h={.variant=&u}; u.hba=&h;
for (int link=0;link<3;link++) {
h.link=link;off=on=resets=0;
assert(exynos_ufs_suspend(&h,SYSTEM,PRE_CHANGE)==0);
assert(!off && !resets);
assert(exynos_ufs_suspend(&h,SYSTEM,POST_CHANGE)==0);
assert(exynos_ufs_resume(&h,SYSTEM)==0);
assert(off==(unsigned)(link==2) && on==off && resets==off);
}
u.opts |= EXYNOS_UFS_OPT_REINIT_PHY_LINK_OFF;
for (int link=0;link<3;link++) {
h.link=link;off=on=resets=0;
assert(exynos_ufs_suspend(&h,SYSTEM,POST_CHANGE)==0);
assert(exynos_ufs_resume(&h,SYSTEM)==0);
assert(off==(unsigned)(link==2) && !on && resets==off);
}
u.opts=0;h.link=1;off=on=resets=0;
assert(exynos_ufs_suspend(&h,SYSTEM,POST_CHANGE)==0);
assert(exynos_ufs_resume(&h,SYSTEM)==0);
assert(off==1 && on==1 && resets==0);
for (int broken=0;broken<2;broken++) {
u.opts=broken ? EXYNOS_UFS_OPT_BROKEN_AUTO_CLK_CTRL : 0;
stopped=false;notifications=0;
exynos_ufs_post_hibern8(&h,UIC_CMD_DME_HIBER_EXIT);
assert(!stopped && !notifications);
exynos_ufs_post_hibern8(&h,UIC_CMD_DME_HIBER_ENTER);
assert(stopped && notifications==1);
}
for (int gs101=0; gs101<2; gs101++) {
u.opts=gs101 ? EXYNOS_UFS_OPT_GS101_REFCLK_CTRL : 0;
registers[HCI_MISC]=1024; registers[HCI_CLKSTOP_CTRL]=4096;
exynos_ufs_ctrl_clkstop(&u,true);
assert(registers[HCI_MISC]==(1024|224|(gs101 ? 2048 : 0)));
assert(registers[HCI_CLKSTOP_CTRL]==(4096|31));
exynos_ufs_ctrl_clkstop(&u,false);
assert(registers[HCI_MISC]==1024 && registers[HCI_CLKSTOP_CTRL]==4096);
}
return 0;
}
'''
phy = (root / 'drivers/phy/samsung/phy-gs101-ufs.c').read_text()
table = re.search(r'static const struct samsung_ufs_phy_cfg tensor_gs101_pre_pwr_hs_config\[\] = \{.*?\n\};', phy, re.S)
assert table, 'The GS101 PHY table is absent.'
p = p.replace('int main(void) {', r"""
struct samsung_ufs_phy_cfg { int id; };
#define PHY_TRSV_REG_CFG_GS101(o,v,d) {2}
#define END_UFS_PHY_CFG {0}
""" + table[0] + r"""
int main(void) {
assert(tensor_gs101_pre_pwr_hs_config[sizeof(tensor_gs101_pre_pwr_hs_config)/sizeof(tensor_gs101_pre_pwr_hs_config[0])-1].id==0);
""")
with tempfile.TemporaryDirectory(prefix='pixel6a-ufs-check-') as work:
    binary = str(Path(work) / 'ufs-check')
    subprocess.run(['clang', '-Wall', '-Wextra', '-Werror',
                    '-Wno-unused-parameter', '-Wno-enum-conversion',
                    '-x', 'c', '-', '-o', binary], input=p, text=True, check=True)
    subprocess.run([binary], check=True)
print('UFS state, PHY clock order, GS101 clock control, and table end checks passed.')
