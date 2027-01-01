// SPDX-License-Identifier: GPL-2.0-only
/* Control both GPU domains through one checked genpd provider. */
#include <linux/clk.h>
#include <linux/delay.h>
#include <linux/io.h>
#include <linux/mfd/syscon.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/of.h>
#include <linux/of_platform.h>
#include <linux/platform_device.h>
#include <linux/pm_domain.h>
#include <linux/pm_runtime.h>
#include <linux/suspend.h>
#include <linux/timekeeping.h>
#include "gpu-event-log.h"
#include <linux/regmap.h>
#include "embedded-sequence.h"
#include "gpu-fdt.h"

static struct regmap *pmu;
static void __iomem *cmu;
static struct embedded_state state;
static struct generic_pm_domain domain = { .name = "pixel6a-gpu-embedded" };
static struct clk_bulk_data clocks[] = { { .id = "busd" }, { .id = "glb" }, { .id = "switch" } };
static DEFINE_MUTEX(control_lock);
static DEFINE_MUTEX(register_lock);
static bool ready, held, allow_off;
static bool auto_off, trace;
module_param(auto_off, bool, 0400);
module_param(trace, bool, 0400);
static void gpu_trace_event(enum gpu_event_id event, int ret);
static bool enable;
module_param(enable, bool, 0400);
static int overlay_id;

static int pmu_read(void *unused, unsigned int offset, u32 *value)
{
    return regmap_read(pmu, offset, value);
}
static int pmu_update(void *unused, unsigned int offset, u32 mask, u32 value)
{
    return regmap_update_bits(pmu, offset, mask, value);
}
static int pmu_atomic_set(void *unused, unsigned int offset, u32 value)
{
    /* The stock atomic value is a bit index. The native PMU owner writes the alias. */
    if (value >= 32)
        return -EINVAL;
    return regmap_write_bits(pmu, offset, BIT(value), BIT(value));
}
static int pmu_wait(void *unused, unsigned int offset, bool on)
{
    u32 value;
    return regmap_read_poll_timeout(pmu, offset, value, !!(value & 1) == on, 50, 20000);
}
static int cmu_read(void *unused, unsigned int offset, u32 *value)
{
    *value = readl(cmu + offset);
    return 0;
}
static int cmu_update(void *unused, unsigned int offset, u32 mask, u32 value)
{
    u32 old = readl(cmu + offset);
    writel((old & ~mask) | (value & mask), cmu + offset);
    return (readl(cmu + offset) & mask) == (value & mask) ? 0 : -EIO;
}
static void delay(void *unused, unsigned int usec)
{
    usleep_range(usec, usec + 20);
}
static const struct embedded_ops ops = { pmu_read, pmu_update, pmu_atomic_set,
                                       pmu_wait, cmu_read, cmu_update, delay, NULL };

#include "parent-bridge.h"
#include "gpu-event-trace.h"
#include "gpu-resume-check.h"

static int gpu_start(struct device *dev)
{
    int ret;

    if (dev->pm_domain != &domain.domain)
        return -EXDEV;
    mutex_lock(&register_lock);
    ret = gpu_resume_ready(READ_ONCE(ready), &state, &parent_state, &ops);
    mutex_unlock(&register_lock);
    return ret;
}

static int gpu_stop(struct device *dev)
{
    return dev->pm_domain == &domain.domain ? 0 : -EXDEV;
}

static int domain_on(struct generic_pm_domain *unused)
{
    int ret;
    mutex_lock(&register_lock);
    gpu_trace_event(GPU_CHILD_ON_BEGIN, 0);
    ret = READ_ONCE(ready) && !state.blocked && !parent_state.blocked ?
          embedded_power_on(&state, &ops) : -EOPNOTSUPP;
    gpu_trace_event(GPU_CHILD_ON_END, ret);
    mutex_unlock(&register_lock);
    return ret;
}
static int domain_off(struct generic_pm_domain *unused)
{
    int ret;
    mutex_lock(&register_lock);
    gpu_trace_event(GPU_CHILD_OFF_BEGIN, 0);
    ret = READ_ONCE(ready) && READ_ONCE(allow_off) && !parent_state.blocked ?
          embedded_power_off(&state, &ops) : -EBUSY;
    gpu_trace_event(GPU_CHILD_OFF_END, ret);
    mutex_unlock(&register_lock);
    return ret;
}

static int provider_probe(struct platform_device *pdev)
{
    struct resource *resource;
    int ret;

    if (pmu)
        return -EBUSY;
    pmu = syscon_regmap_lookup_by_compatible("google,gs101-pmu");
    if (IS_ERR(pmu)) {
        ret = PTR_ERR(pmu);
        pmu = NULL;
        return ret;
    }
    ret = embedded_parent(&ops);
    if (ret)
        goto fail;
    resource = platform_get_resource(pdev, IORESOURCE_MEM, 0);
    if (!resource || resource->start != 0x1c400000 || resource_size(resource) != 0x8000) {
        ret = -EINVAL;
        goto fail;
    }
    cmu = devm_platform_ioremap_resource(pdev, 0);
    if (IS_ERR(cmu)) {
        ret = PTR_ERR(cmu);
        goto fail;
    }
    resource = platform_get_resource(pdev, IORESOURCE_MEM, 1);
    if (!resource || resource->start != 0x1c420000 || resource_size(resource) != 0x1000) {
        ret = -EINVAL;
        goto fail;
    }
    sysreg = devm_platform_ioremap_resource(pdev, 1);
    if (IS_ERR(sysreg)) {
        ret = PTR_ERR(sysreg);
        goto fail;
    }
    ret = devm_clk_bulk_get(&pdev->dev, ARRAY_SIZE(clocks), clocks);
    if (ret)
        goto fail;
    ret = clk_bulk_prepare_enable(ARRAY_SIZE(clocks), clocks);
    if (ret)
        goto fail;
    parent_state.clocks_active = true;
    state.last_error = embedded_snapshot(&state, &ops);
    ready = state.last_error == 0;
    if (!ready) {
        ret = state.last_error;
        goto fail_clocks;
    }
    parent_domain.power_on = parent_domain_on;
    parent_domain.power_off = parent_domain_off;
    ret = pm_genpd_init(&parent_domain, NULL, false);
    if (ret)
        goto fail_clocks;
    domain.dev_ops.start = gpu_start;
    domain.dev_ops.stop = gpu_stop;
    domain.power_on = domain_on;
    domain.power_off = domain_off;
    ret = pm_genpd_init(&domain, NULL, false);
    if (ret)
        goto fail_parent;
    ret = pm_genpd_add_subdomain(&parent_domain, &domain);
    if (ret)
        goto fail_child;
    ret = of_genpd_add_provider_onecell(pdev->dev.of_node, &domain_data);
    if (!ret)
        return 0;
    pm_genpd_remove_subdomain(&parent_domain, &domain);
fail_child:
    pm_genpd_remove(&domain);
fail_parent:
    pm_genpd_remove(&parent_domain);
fail_clocks:
    parent_state.clocks_active = false;
    clk_bulk_disable_unprepare(ARRAY_SIZE(clocks), clocks);
fail:
    pmu = NULL;
    ready = false;
    return ret;
}

static int status_get_locked(char *buffer, const struct kernel_param *unused)
{
    u32 parent, embedded, values[7];
    unsigned int index;
    int ret;

    if (!READ_ONCE(ready) || !pmu || !cmu)
        return -ENODEV;
    ret = pmu_read(NULL, 0x1e04, &parent);
    if (!ret)
        ret = pmu_read(NULL, 0x2004, &embedded);
    if (ret)
        return ret;
    if (!(parent & 1) || !parent_state.clocks_active ||
        parent_state.blocked || state.blocked)
        return sysfs_emit(buffer, "ready=%u held=%u allow_off=%u parent=%u embedded=%u blocked=%u error=%d restore_error=%d on_count=%u off_count=%u parent_blocked=%u parent_error=%d parent_restore_error=%d parent_on_count=%u parent_off_count=%u clocks=unavailable\n",
                          ready, held, allow_off, parent & 1, embedded & 1, state.blocked,
                          state.last_error, state.restore_error, state.on_count, state.off_count,
                          parent_state.blocked, parent_state.last_error, parent_state.restore_error,
                          parent_state.on_count, parent_state.off_count);
    for (index = 0; index < 7; index++)
        values[index] = readl(cmu + embedded_offsets[index]) & embedded_masks[index];
    return sysfs_emit(buffer, "ready=%u held=%u allow_off=%u parent=%u embedded=%u blocked=%u error=%d restore_error=%d on_count=%u off_count=%u parent_blocked=%u parent_error=%d parent_restore_error=%d parent_on_count=%u parent_off_count=%u clocks=%x,%x,%x,%x,%x,%x,%x\n",
                      ready, held, allow_off, parent & 1, embedded & 1, state.blocked,
                      state.last_error, state.restore_error, state.on_count, state.off_count,
                      parent_state.blocked, parent_state.last_error, parent_state.restore_error, parent_state.on_count, parent_state.off_count,
                      values[0], values[1], values[2], values[3], values[4], values[5], values[6]);
}
static int status_get(char *buffer, const struct kernel_param *parameter)
{
    int ret;
    mutex_lock(&register_lock);
    ret = status_get_locked(buffer, parameter);
    mutex_unlock(&register_lock);
    return ret;
}
static const struct kernel_param_ops status_ops = { .get = status_get };
module_param_cb(status, &status_ops, NULL, 0400);

static int mismatch_get(char *buffer, const struct kernel_param *unused)
{
    const struct parent_register *r;
    int ret;

    /* Read the saved check result. Do not access hardware. */
    mutex_lock(&register_lock);
    if (!parent_state.mismatch_valid) {
        ret = sysfs_emit(buffer, "valid=0\n");
    } else {
        r = &parent_registers[parent_state.mismatch_index];
        ret = sysfs_emit(buffer,
                        "valid=1 index=%u region=%u offset=%x mask=%x expected=%x actual=%x\n",
                        parent_state.mismatch_index, r->region, r->offset,
                        r->mask, parent_state.mismatch_expected,
                        parent_state.mismatch_actual);
    }
    mutex_unlock(&register_lock);
    return ret;
}
static const struct kernel_param_ops mismatch_ops = { .get = mismatch_get };
module_param_cb(mismatch, &mismatch_ops, NULL, 0400);

static int hold_set(const char *text, const struct kernel_param *unused)
{
    struct device_node *node;
    struct platform_device *pdev;
    bool requested;
    u32 powered;
    int ret = kstrtobool(text, &requested);

    if (ret)
        return ret;
    node = of_find_node_by_path("/soc@0/gpu@1c500000");
    if (!node)
        return -ENODEV;
    pdev = of_find_device_by_node(node);
    of_node_put(node);
    if (!pdev)
        return -ENODEV;
    mutex_lock(&control_lock);
    if (!ready || state.blocked || parent_state.blocked) {
        ret = -EOPNOTSUPP;
        goto out;
    }
    if (!pdev->dev.driver || pdev->dev.pm_domain != &domain.domain) {
        ret = -EXDEV;
        goto out;
    }
    if (requested == held) {
        ret = requested ? 0 : -EINVAL;
        goto out;
    }
    if (requested) {
        WRITE_ONCE(allow_off, false);
        ret = pm_runtime_resume_and_get(&pdev->dev);
        if (ret >= 0) {
            held = true;
            ret = 0;
        }
    } else {
        WRITE_ONCE(allow_off, true);
        dev_pm_genpd_synced_poweroff(&pdev->dev);
        ret = pm_runtime_put_sync_suspend(&pdev->dev);
        if (ret >= 0) {
            ret = pmu_read(NULL, 0x2004, &powered);
            if (!ret && (powered & 1))
                ret = -EBUSY;
        }
        if (!ret) {
            held = false;
        } else {
            WRITE_ONCE(allow_off, false);
            int rollback = pm_runtime_resume_and_get(&pdev->dev);
            if (rollback < 0) {
                held = ready = false;
                state.blocked = true;
            }
        }
    }
out:
    mutex_unlock(&control_lock);
    put_device(&pdev->dev);
    return ret;
}
static const struct kernel_param_ops hold_ops = { .set = hold_set };
module_param_cb(hold, &hold_ops, NULL, 0200);

static const struct of_device_id matches[] = {
    { .compatible = "google,pixel6a-gpu-power-domain" }, { }
};
static struct platform_driver driver = {
    .probe = provider_probe,
    .driver = { .name = "pixel6a-gpu-power", .of_match_table = matches,
                .suppress_bind_attrs = true, .pm = &provider_pm_ops }
};
static int __init gpu_init(void)
{
    struct device_node *gpu;
    int ret;

    if (!enable || !of_machine_is_compatible("google,gs101-bluejay"))
        return -ENODEV;
    gpu = of_find_node_by_path("/soc@0/gpu@1c500000");
    if (gpu) {
        of_node_put(gpu);
        return -EBUSY;
    }
    WRITE_ONCE(allow_off, auto_off);
    ret = register_pm_notifier(&gpu_pm_notifier);
    if (ret)
        return ret;
    ret = platform_driver_register(&driver);
    if (ret) {
        unregister_pm_notifier(&gpu_pm_notifier);
        return ret;
    }
    ret = of_overlay_fdt_apply(gpu_fdt, sizeof(gpu_fdt), &overlay_id, NULL);
    if (ret) {
        /* Keep callback code loaded after a partial overlay failure. */
        WRITE_ONCE(ready, false);
        pr_err("GPU overlay failed: %d. Reboot for recovery.\n", ret);
    }
    return 0;
}
module_init(gpu_init);
/* Keep the provider and its clock references until reboot. */
MODULE_DESCRIPTION("Checked GS101 GPU parent and child power domains");
MODULE_LICENSE("GPL");
