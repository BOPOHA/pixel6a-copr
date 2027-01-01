/* SPDX-License-Identifier: GPL-2.0-only */
/* Share the GPU register owner between the parent and child domains. */
#include <linux/arm-smccc.h>
#include <linux/iopoll.h>
#include "parent-sequence.h"

static void __iomem *sysreg;
static struct parent_state parent_state;
static struct generic_pm_domain parent_domain = { .name = "pixel6a-gpu-parent" };
static struct generic_pm_domain *gpu_domains[] = { &parent_domain, &domain };
static struct genpd_onecell_data domain_data = {
    .domains = gpu_domains, .num_domains = ARRAY_SIZE(gpu_domains),
};
static bool parent_allow_off;
module_param_named(parent_off, parent_allow_off, bool, 0600);

static int parent_register_address(unsigned int region, unsigned int offset,
                                   void __iomem **address)
{
    if (region == 0 && offset <= 0x7ffc)
        *address = cmu + offset;
    else if (region == 1 && offset <= 0xffc)
        *address = sysreg + offset;
    else
        return -ERANGE;
    return (offset & 3) ? -EINVAL : 0;
}
static int parent_register_read(void *unused, unsigned int region,
                               unsigned int offset, u32 *value)
{
    void __iomem *address;
    u32 powered;
    int ret = pmu_read(NULL, 0x1e04, &powered);

    if (ret || !(powered & 1))
        return ret ?: -EHOSTDOWN;
    ret = parent_register_address(region, offset, &address);
    if (!ret)
        *value = readl(address);
    return ret;
}
static int parent_register_write(void *unused, unsigned int region,
                                unsigned int offset, u32 mask, u32 value)
{
    void __iomem *address;
    u32 old, check_mask = mask;
    int ret = parent_register_read(NULL, region, offset, &old);

    if (ret)
        return ret;
    ret = parent_register_address(region, offset, &address);
    if (ret)
        return ret;
    writel((old & ~mask) | (value & mask), address);
    /* PLL STABLE can change after the write. Check it with the bounded wait. */
    if (region == 0 && (offset == 0x14c || offset == 0x18c))
        check_mask &= ~0x20000000u;
    return (readl(address) & check_mask) == (value & check_mask) ? 0 : -EIO;
}
static int parent_register_wait(void *unused, unsigned int region,
                               unsigned int offset, u32 mask, u32 value)
{
    void __iomem *address;
    u32 old;
    int ret = parent_register_read(NULL, region, offset, &old);

    if (ret)
        return ret;
    ret = parent_register_address(region, offset, &address);
    if (ret)
        return ret;
    return readl_poll_timeout(address, old, (old & mask) == value, 50, 20000);
}
static int parent_secure(void *unused, bool on)
{
    struct arm_smccc_res result;

    /* Stock exynos_pd_tz_save/restore uses these four arguments. */
    arm_smccc_smc(0x82000410, on ? 1 : 0, 0x1c410204, 2,
                  0, 0, 0, 0, &result);
    return (int)result.a0;
}
static int parent_clocks_on(void *unused)
{
    return clk_bulk_prepare_enable(ARRAY_SIZE(clocks), clocks);
}
static void parent_clocks_off(void *unused)
{
    clk_bulk_disable_unprepare(ARRAY_SIZE(clocks), clocks);
}
static const struct parent_ops parent_ops = {
    pmu_read, pmu_update, pmu_wait, parent_register_read,
    parent_register_write, parent_register_wait, parent_secure,
    parent_clocks_on, parent_clocks_off, NULL,
};
static int parent_domain_on(struct generic_pm_domain *unused)
{
    int ret;

    mutex_lock(&register_lock);
    gpu_trace_event(GPU_PARENT_ON_BEGIN, 0);
    ret = READ_ONCE(ready) ? parent_power_on(&parent_state, &parent_ops) : -EOPNOTSUPP;
    gpu_trace_event(GPU_PARENT_ON_END, ret);
    mutex_unlock(&register_lock);
    return ret;
}
static int parent_domain_off(struct generic_pm_domain *unused)
{
    int ret;

    mutex_lock(&register_lock);
    gpu_trace_event(GPU_PARENT_OFF_BEGIN, 0);
    ret = READ_ONCE(ready) && READ_ONCE(parent_allow_off) ?
          parent_power_off(&parent_state, &parent_ops) : -EBUSY;
    gpu_trace_event(GPU_PARENT_OFF_END, ret);
    mutex_unlock(&register_lock);
    return ret;
}
