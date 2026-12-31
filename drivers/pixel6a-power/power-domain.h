// SPDX-License-Identifier: GPL-2.0-only
/* Use the complete public GS101 local power sequence through genpd. */
#include <linux/arm-smccc.h>
#include <linux/clk.h>
#include <linux/io.h>
#include <linux/mfd/syscon.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/of.h>
#include <linux/platform_device.h>
#include <linux/pm_domain.h>
#include <linux/pm_runtime.h>
#include <linux/regmap.h>


struct saved_register { u8 region; u16 offset; u32 mask; };
#include DOMAIN_SAVE_HEADER
static bool enable, ready, held, context_match, allow_off;
static int test_error;
static unsigned int off_count, on_count, status;
module_param(enable, bool, 0400);
module_param(ready, bool, 0400);
module_param(held, bool, 0400);
module_param(context_match, bool, 0400);
module_param(test_error, int, 0400);
module_param(off_count, uint, 0400);
module_param(on_count, uint, 0400);
module_param(status, uint, 0400);
static struct regmap *pmu;
static struct clk_bulk_data clocks[] = { DOMAIN_CLOCKS };
static bool clocks_active;
static void __iomem *regions[2];
static u32 saved[ARRAY_SIZE(registers)];
static struct device *consumer;
static DEFINE_MUTEX(control_lock);
static int overlay_id;
static struct generic_pm_domain domain = { .name = "pixel6a-" DOMAIN_NAME };

static int clocks_on(void)
{
    int ret;

    if (clocks_active)
        return 0;
    ret = clk_bulk_prepare_enable(ARRAY_SIZE(clocks), clocks);
    if (!ret)
        clocks_active = true;
    return ret;
}

static void clocks_off(void)
{
    if (clocks_active) {
        clk_bulk_disable_unprepare(ARRAY_SIZE(clocks), clocks);
        clocks_active = false;
    }
}

static int secure_power(bool on)
{
    struct arm_smccc_res res;

    /* Google gs101-pm-domains.dtsi defines the domain secure-state address. */
    arm_smccc_smc(0x82000410, on ? 1 : 0, DOMAIN_SECURE, 2,
                  0, 0, 0, 0, &res);
    return (int)res.a0 ? -EIO : 0;
}

static int set_power(bool on)
{
    int ret;

    ret = regmap_update_bits(pmu, DOMAIN_CONFIG, BIT(0), on ? BIT(0) : 0);
    if (ret)
        return ret;
    return regmap_read_poll_timeout(pmu, DOMAIN_STATUS, status,
                                   !!(status & BIT(0)) == on, 50, 20000);
}

static int save_context(void)
{
    unsigned int index;
    int ret = regmap_read(pmu, DOMAIN_STATUS, &status);

    if (ret || !(status & BIT(0)) || !clocks_active)
        return ret ?: -EHOSTDOWN;
    for (index = 0; index < ARRAY_SIZE(registers); index++) {
        const struct saved_register *r = &registers[index];
        saved[index] = readl(regions[r->region] + r->offset) & r->mask;
    }
    return 0;
}

#ifndef DOMAIN_RESTORE_STEP
#define DOMAIN_RESTORE_STEP(index) 0
#endif

static int restore_power(void)
{
    unsigned int index;
    int ret = clocks_on();

    if (ret)
        return ret;
    ret = set_power(true);
    if (ret)
        return ret;
    ret = secure_power(true);
    if (ret)
        return ret;
    for (index = 0; index < ARRAY_SIZE(registers); index++) {
        const struct saved_register *r = &registers[index];
        writel(saved[index], regions[r->region] + r->offset);
        ret = DOMAIN_RESTORE_STEP(index);
        if (ret)
            return ret;
    }
    context_match = true;
    for (index = 0; index < ARRAY_SIZE(registers); index++) {
        const struct saved_register *r = &registers[index];
        if ((readl(regions[r->region] + r->offset) & r->mask) != saved[index])
            context_match = false;
    }
    return context_match ? 0 : -EUCLEAN;
}

static int domain_on(struct generic_pm_domain *unused)
{
    int ret = restore_power();

    if (!ret)
        on_count++;
    test_error = ret;
    return ret;
}

#ifndef DOMAIN_PRE_OFF
#define DOMAIN_PRE_OFF() 0
#endif

static int domain_off(struct generic_pm_domain *unused)
{
    int ret;
    int rollback;

    if (!READ_ONCE(allow_off))
        return -EBUSY;
    ret = save_context();
    if (ret)
        goto out;
    ret = DOMAIN_PRE_OFF();
    if (!ret)
        ret = secure_power(false);
    if (!ret)
        ret = set_power(false);
    if (ret) {
        rollback = restore_power();
        if (rollback)
            pr_err("pixel6a-" DOMAIN_NAME ": power restoration failed (%d).\n", rollback);
        goto out;
    }
    clocks_off();
    off_count++;
out:
    test_error = ret;
    return ret;
}

static int provider_probe(struct platform_device *pdev)
{
    struct regmap *map;
    unsigned int index;
    int ret;

    if (pmu)
        return -EBUSY;
    map = syscon_regmap_lookup_by_compatible("google,gs101-pmu");
    if (IS_ERR(map))
        return PTR_ERR(map);
    ret = regmap_read(map, DOMAIN_STATUS, &status);
    if (ret || !(status & BIT(0)))
        return ret ?: -EHOSTDOWN;
    for (index = 0; index < ARRAY_SIZE(regions); index++) {
        regions[index] = devm_platform_ioremap_resource(pdev, index);
        if (IS_ERR(regions[index]))
            return PTR_ERR(regions[index]);
    }
    ret = devm_clk_bulk_get(&pdev->dev, ARRAY_SIZE(clocks), clocks);
    if (ret)
        return ret;
    pmu = map;
    ret = clocks_on();
    if (ret)
        goto fail;
    ret = save_context();
    if (ret)
        goto fail;
    domain.power_on = domain_on;
    domain.power_off = domain_off;
    ret = pm_genpd_init(&domain, NULL, false);
    if (ret)
        goto fail;
    ret = of_genpd_add_provider_simple(pdev->dev.of_node, &domain);
    if (!ret)
        return 0;
    pm_genpd_remove(&domain);
fail:
    clocks_off();
    pmu = NULL;
    return ret;
}

static int consumer_probe(struct platform_device *pdev)
{
    int ret;

    pm_runtime_enable(&pdev->dev);
    ret = pm_runtime_resume_and_get(&pdev->dev);
    if (ret < 0) {
        pm_runtime_disable(&pdev->dev);
        return ret;
    }
    consumer = &pdev->dev;
    held = ready = true;
    return 0;
}

static int probe(struct platform_device *pdev)
{
    if (of_device_is_compatible(pdev->dev.of_node, "google,pixel6a-" DOMAIN_NAME "-power-domain"))
        return provider_probe(pdev);
    return consumer_probe(pdev);
}

static int hold_set(const char *value, const struct kernel_param *unused)
{
    bool requested;
    int ret = kstrtobool(value, &requested);

    if (ret)
        return ret;
    mutex_lock(&control_lock);
    if (!ready)
        ret = -EAGAIN;
    else if (requested != held) {
        WRITE_ONCE(allow_off, !requested);
        if (!requested)
            dev_pm_genpd_synced_poweroff(consumer);
        ret = requested ? pm_runtime_resume_and_get(consumer) :
                          pm_runtime_put_sync_suspend(consumer);
        if (!requested && ret >= 0 && (test_error || (status & BIT(0))))
            ret = test_error ?: -EBUSY;
        if (ret >= 0) {
            held = requested;
            ret = 0;
        } else if (!requested) {
            WRITE_ONCE(allow_off, false);
            /* The failed put has already removed the usage reference. */
            int rollback = pm_runtime_resume_and_get(consumer);

            if (rollback < 0) {
                held = ready = false;
                pr_err("pixel6a-" DOMAIN_NAME ": consumer restoration failed (%d).\n", rollback);
            }
        }
    }
    mutex_unlock(&control_lock);
    return ret;
}
static const struct kernel_param_ops hold_ops = { .set = hold_set };
module_param_cb(hold, &hold_ops, NULL, 0200);

static const struct of_device_id matches[] = {
    { .compatible = "google,pixel6a-" DOMAIN_NAME "-power-domain" },
    { .compatible = "google,pixel6a-" DOMAIN_NAME "-power-check" }, { }
};
static struct platform_driver driver = {
    .probe = probe,
    .driver = { .name = "pixel6a-" DOMAIN_NAME "-power", .of_match_table = matches,
                .suppress_bind_attrs = true }
};

static int __init init(void)
{
    struct device_node *node;
    const char * const native_matches[] = { DOMAIN_NATIVE_MATCHES };
    unsigned int index;
    int ret;

    if (!enable || !of_machine_is_compatible("google,gs101-bluejay"))
        return -ENODEV;
    for (index = 0; index < ARRAY_SIZE(native_matches); index++) {
        node = of_find_compatible_node(NULL, NULL, native_matches[index]);
        if (node) {
            of_node_put(node);
            return -EBUSY;
        }
    }
    ret = platform_driver_register(&driver);
    if (ret)
        return ret;
    ret = of_overlay_fdt_apply(DOMAIN_FDT, sizeof(DOMAIN_FDT), &overlay_id, NULL);
    if (ret)
        platform_driver_unregister(&driver);
    return ret;
}
module_init(init);
/* Keep the provider and its saved power state until reboot. */
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Checked GS101 " DOMAIN_NAME " power domain");
