#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test scan admission and bounded system-sleep preparation."""
from pathlib import Path
import re,subprocess,tempfile
base=Path('drivers/net/wireless/broadcom/bcmdhd4389')
scan=(base/'wl_cfgscan.c').read_text()
pm=(base/'dhd_linux.c').read_text()
functions=[]
for source,head in ((scan,'static bool\nis_scan_allowed'),(pm,'static int dhd_pm_callback')):
    m=re.search(re.escape(head)+r'\(.*?\n\{.*?\n\}',source,re.S)
    assert m
    functions.append(m[0])
program=r'''
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#define TRUE true
#define FALSE false
#define IS_ENABLED(x) (x)
#define READ_ONCE(x) (x)
#define WL_ERR(args) ((void)0)
#define WL_DBG(args) ((void)0)
#define DHD_ERROR(args) ((void)0)
#define BCM_REFERENCE(x) ((void)(x))
#define GCC_DIAGNOSTIC_PUSH_SUPPRESS_CAST() ((void)0)
#define GCC_DIAGNOSTIC_POP() ((void)0)
#define container_of(ptr,type,member) ((type *)((char *)(ptr)-offsetof(type,member)))
#define DHD_GENERAL_LOCK(pub, flags) ((void)(flags))
#define DHD_GENERAL_UNLOCK(pub, flags) ((void)(flags))
#define DHD_BUS_BUSY_SET_IN_PM_CALLBACK(pub) (busy=true)
#define DHD_BUS_BUSY_CLEAR_IN_PM_CALLBACK(pub) (busy=false)
#define WL_DRV_STATUS_SENDING_AF_FRM_EXT(cfg) false
#define LINUX_VERSION_CODE 700000
#define KERNEL_VERSION(a,b,c) ((a)*10000+(b)*100+(c))
#define DHD_USE_PM_SLEEP 1
#define WL_CFG80211 1
enum { NOTIFY_DONE,PM_HIBERNATION_PREPARE,PM_SUSPEND_PREPARE,PM_POST_HIBERNATION,PM_POST_SUSPEND };
enum { SCANNING,CONNECTING,SCAN_ABORTING };
struct notifier_block { int unused; };
typedef struct { bool up,in_suspend; } dhd_pub_t;
struct bcm_cfg80211 { dhd_pub_t *pub; void *scan_request; struct { bool in_progress; } loc; bool scanning; };
struct net_device { struct bcm_cfg80211 *cfg; };
struct dhd_info { struct notifier_block pm_notifier; dhd_pub_t pub; struct net_device *net; };
typedef struct dhd_info dhd_info_t;
static bool busy;
static unsigned long jiffies;
static unsigned int waits, remaining_wakes;
static bool persistent_wake;
#define msecs_to_jiffies(x) (x)
#define time_before(a,b) ((long)((a)-(b)) < 0)
static void msleep(unsigned int ms) { assert(busy); waits++; jiffies+=ms; }
static bool dhd_os_check_wakelock_all(dhd_pub_t *pub)
{ assert(pub->in_suspend); if (persistent_wake) return true; if (remaining_wakes) { remaining_wakes--;return true; } return false; }
static unsigned int cancels,transitions;
static bool wl_get_drv_status_all(struct bcm_cfg80211 *cfg,int status) { (void)status; return cfg->scanning; }
static void wl_clr_drv_status_all(struct bcm_cfg80211 *cfg,int status) { (void)status; cfg->scanning=false; }
static bool wl_get_drv_status(struct bcm_cfg80211 *cfg,int status,struct net_device *ndev) { (void)cfg;(void)status;(void)ndev;return false; }
static int dhd_suspend_resume_helper(struct dhd_info *info,bool suspend,int force)
{ (void)force; assert(busy); info->pub.in_suspend=suspend; transitions++;return 0; }
static struct net_device *dhd_idx2net(dhd_pub_t *pub,int index)
{ (void)index; return container_of(pub,struct dhd_info,pub)->net; }
static struct bcm_cfg80211 *wl_get_cfg(struct net_device *net) { return net->cfg; }
static void wl_cfgscan_cancel_scan(struct bcm_cfg80211 *cfg)
{ assert(busy && cfg->pub->in_suspend); cancels++;cfg->scanning=false;cfg->scan_request=NULL; }
'''+ '\n'.join(functions)+r'''
int main(void)
{
    struct dhd_info info={.pub={.up=true}};
    struct bcm_cfg80211 cfg={.pub=&info.pub};
    struct net_device net={.cfg=&cfg}; info.net=&net;
    assert(is_scan_allowed(&cfg,&net));
    for (int prepare=PM_HIBERNATION_PREPARE;prepare<=PM_SUSPEND_PREPARE;prepare++) {
        unsigned int before=cancels;
        cfg.scanning=true;cfg.scan_request=&cfg;
        assert(dhd_pm_callback(&info.pm_notifier,prepare,NULL)==NOTIFY_DONE);
        assert(info.pub.in_suspend && !busy);
        assert(cancels-before==CONFIG_PCIE_GS101);
        if (CONFIG_PCIE_GS101) {
            assert(!cfg.scanning && !cfg.scan_request);
            assert(!is_scan_allowed(&cfg,&net));
        }
        cfg.scanning=false;
        assert(dhd_pm_callback(&info.pm_notifier,prepare+2,NULL)==NOTIFY_DONE);
        assert(!info.pub.in_suspend && !busy);
        assert(is_scan_allowed(&cfg,&net));
    }
    unsigned int before=cancels;
    cfg.scanning=false;
    remaining_wakes=3;
    waits=0;
    assert(dhd_pm_callback(&info.pm_notifier,PM_SUSPEND_PREPARE,NULL)==NOTIFY_DONE);
    assert(waits==(CONFIG_PCIE_GS101 ? 3U : 0U));
    assert(dhd_pm_callback(&info.pm_notifier,PM_POST_SUSPEND,NULL)==NOTIFY_DONE);
    remaining_wakes=0;
    persistent_wake=true;
    waits=0;
    assert(dhd_pm_callback(&info.pm_notifier,PM_SUSPEND_PREPARE,NULL)==NOTIFY_DONE);
    assert(waits==(CONFIG_PCIE_GS101 ? 100U : 0U));
    assert(persistent_wake);
    persistent_wake=false;
    assert(dhd_pm_callback(&info.pm_notifier,PM_POST_SUSPEND,NULL)==NOTIFY_DONE);
    before=cancels;
    info.net=NULL;
    assert(dhd_pm_callback(&info.pm_notifier,PM_SUSPEND_PREPARE,NULL)==NOTIFY_DONE);
    assert(cancels==before);
    info.pub.up=false;
    before=transitions;
    assert(dhd_pm_callback(&info.pm_notifier,PM_POST_SUSPEND,NULL)==NOTIFY_DONE);
    assert(transitions==before);
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-scan-test-') as tmp:
    src=Path(tmp)/'test.c';src.write_text(program)
    for gs101 in (0,1):
        exe=Path(tmp)/('test'+str(gs101))
        subprocess.run(['/usr/bin/clang','-Wall','-Wextra','-Werror','-Wno-unused-parameter','-DCONFIG_PCIE_GS101='+str(gs101),str(src),'-o',str(exe)],check=True)
        subprocess.run([str(exe)],check=True)
print('Scan admission, PM callback, and bounded wake-lock wait tests passed.')
