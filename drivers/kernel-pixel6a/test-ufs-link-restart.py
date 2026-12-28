#!/usr/bin/python3
# SPDX-License-Identifier: MIT
import re
import subprocess
import sys
import tempfile
from pathlib import Path

source = (Path(sys.argv[1]) / 'drivers/ufs/host/ufs-exynos.c').read_text()
functions = []
for name in ('exynos_ufs_phy_init', 'gs101_ufs_pre_link', 'exynos_ufs_pre_link'):
    match = re.search(r'static int ' + name + r'\([^;{]*\)\n\{.*?\n\}', source, re.S)
    assert match, name
    functions.append(match[0])
prefix = r'''
#include <assert.h>
#include <stdbool.h>
typedef unsigned int u32;
#define EXYNOS_UFS_OPT_SKIP_CONFIG_PHY_ATTR 32
#define RX_LINE_RESET_TIME 1
#define TX_LINE_RESET_TIME 1
#define NSEC_PER_MSEC 1000000
#define NSEC_PER_SEC 1000000000
#define DIV_ROUND_UP(n,d) (((n)+(d)-1)/(d))
#define UIC_ARG_MIB(a) (a)
#define UIC_ARG_MIB_SEL(a,lane) ((a)+(lane)*65536)
#define for_each_ufs_rx_lane(u,i) for ((i)=0;(i)<2;(i)++)
#define for_each_ufs_tx_lane(u,i) for ((i)=0;(i)<2;(i)++)
enum {
COMP_CLK_PERIOD=0x10000, VND_RX_CLK_PRD=0x10100,
VND_RX_CLK_PRD_EN, VND_RX_LINERESET_VALUE2,
VND_RX_LINERESET_VALUE1, VND_RX_LINERESET_VALUE0,
VND_TX_CLK_PRD, VND_TX_CLK_PRD_EN, VND_TX_LINERESET_PVALUE2,
VND_TX_LINERESET_PVALUE1, VND_TX_LINERESET_PVALUE0,
PA_LOCAL_TX_LCC_ENABLE, N_DEVICEID, N_DEVICEID_VALID,
T_PEERDEVICEID=0x4021, T_CONNECTIONSTATE=0x4020,
CPORT_IDLE=0, CPORT_CONNECTED=1,
DFES_DEF_L2_ERRS=2, DFES_DEF_L3_ERRS=3, DFES_DEF_L4_ERRS=4,
UNIPRO_L2=2, UNIPRO_L3=3, UNIPRO_L4=4, PRE_CHANGE=0
};
struct exynos_ufs;
struct ufs_hba {struct exynos_ufs *variant;void *dev;};
struct phy {unsigned int power_count,init_count;};
struct drvdata {int (*pre_link)(struct exynos_ufs *);};
struct exynos_ufs {
struct ufs_hba *hba; struct drvdata *drv_data;
unsigned long mclk_rate; unsigned int opts,avail_ln_rx,avail_ln_tx;
struct phy *phy;
};
static bool clocks, unipro, phy_ready;
#define WARN(condition, ...) assert(!(condition))
#define dev_err(...) ((void)0)
#define PA_AVAILRXDATALANES 0x1520
#define PA_AVAILTXDATALANES 0x1540
static int ufshcd_dme_get(struct ufs_hba *h,int a,unsigned int *v) {(void)h;(void)a;*v=2;return 0;}
static void phy_set_bus_width(struct phy *p,unsigned int n) {(void)p;assert(n==2);}
static int phy_init(struct phy *p) {p->init_count++;return 0;}
static void phy_exit(struct phy *p) {assert(p->init_count && !p->power_count);p->init_count--;}
static void phy_power_off(struct phy *p) {assert(p->power_count);p->power_count--; }
static int connection, peer, phy_result, phy_calls, attribute_calls;
static struct exynos_ufs *ufshcd_get_variant(struct ufs_hba *h) {return h->variant;}
static void exynos_ufs_config_intr(struct exynos_ufs *u,int a,int b) {(void)u;assert(a==b);}
static void exynos_ufs_set_unipro_pclk_div(struct exynos_ufs *u) {(void)u;}
static int exynos_ufs_setup_clocks(struct ufs_hba *h,bool on,int stage) {
(void)h;assert(on && stage==PRE_CHANGE);clocks=true;return 0;
}
static void exynos_ufs_config_unipro(struct exynos_ufs *u) {(void)u;assert(clocks);unipro=true;}
static u32 get_mclk_period_unipro_18(struct exynos_ufs *u) {(void)u;return 1;}
static void unipro_writel(struct exynos_ufs *u,u32 v,u32 a) {(void)u;(void)v;(void)a;assert(clocks && unipro);}
static int ufshcd_dme_set(struct ufs_hba *h,u32 attr,u32 value) {
(void)h;assert(clocks && unipro);
if (attr==T_CONNECTIONSTATE) connection=value;
if (attr==T_PEERDEVICEID) {assert(connection==CPORT_IDLE);peer=value;}
return 0;
}
static int phy_power_on(struct phy *p) {
assert(clocks && unipro && peer==1 && connection==CPORT_CONNECTED);
assert(p->init_count==1 && !p->power_count);
phy_calls++;phy_ready=(phy_result==0);
if (!phy_result) p->power_count++;
return phy_result;
}
static void exynos_ufs_config_phy_time_attr(struct exynos_ufs *u) {(void)u;assert(phy_ready);attribute_calls++;}
static void exynos_ufs_config_phy_cap_attr(struct exynos_ufs *u) {(void)u;assert(phy_ready);attribute_calls++;}
'''
suffix = r'''
int main(void) {
struct drvdata data={.pre_link=gs101_ufs_pre_link};
struct phy phy={0};
struct exynos_ufs u={.drv_data=&data,.mclk_rate=1000000,.phy=&phy};
struct ufs_hba h={.variant=&u};u.hba=&h;
for (int failure=0;failure<2;failure++) {
for (int skip=0;skip<2;skip++) {
clocks=unipro=phy_ready=false;
connection=CPORT_CONNECTED;peer=0;phy_calls=attribute_calls=0;
phy_result=failure ? -5 : 0;
u.opts=skip ? EXYNOS_UFS_OPT_SKIP_CONFIG_PHY_ATTR : 0;
assert(exynos_ufs_pre_link(&h)==phy_result);
assert(phy_calls==1 && connection==CPORT_CONNECTED && peer==1);
assert(attribute_calls==((skip || failure) ? 0 : 2));
assert(phy.init_count==(unsigned)(!failure) && phy.power_count==(unsigned)(!failure));
}}
phy_result=0;u.opts=EXYNOS_UFS_OPT_SKIP_CONFIG_PHY_ATTR;
assert(exynos_ufs_pre_link(&h)==0);
for (int cycle=0;cycle<10;cycle++) {
phy_power_off(&phy);
assert(phy.init_count==1 && !phy.power_count);
assert(exynos_ufs_pre_link(&h)==0);
assert(phy.init_count==1 && phy.power_count==1);
}
phy_power_off(&phy);phy_exit(&phy);
assert(!phy.init_count && !phy.power_count);
return 0;
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-ufs-restart-') as directory:
    binary = str(Path(directory) / 'test')
    subprocess.run(['clang', '-Wall', '-Wextra', '-Werror', '-x', 'c', '-', '-o', binary],
                   input=prefix + '\n'.join(functions) + suffix, text=True, check=True)
    subprocess.run([binary], check=True)
print('UFS link restart order, connection state, PHY errors, and init balance checks passed.')
