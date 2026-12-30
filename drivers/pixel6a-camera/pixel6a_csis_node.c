// SPDX-License-Identifier: GPL-2.0-only
/*
 * Manual Bluejay CSI power test. The public GS101 PMUCAL source defines
 * the save order. The existing MFC test defines the secure power calls.
 * Keep all camera sensors off. Restore the initial active domain state.
 */
#include <dt-bindings/clock/google,gs101.h>
#include <linux/arm-smccc.h>
#include <linux/clk.h>
#include <linux/delay.h>
#include <linux/io.h>
#include <linux/mfd/syscon.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/of_platform.h>
#include <linux/platform_device.h>
#include <linux/pm_domain.h>
#include <linux/mutex.h>
#include "csis-fdt.h"
#include <linux/regmap.h>

struct saved_register { u8 region; u16 offset; u32 mask; };
#include "csis-save.h"
static bool enable, restored, context_match;
static int test_error;
module_param(enable, bool, 0400);
module_param(restored, bool, 0400);
module_param(context_match, bool, 0400);
module_param(test_error, int, 0400);
static unsigned int before_status, off_status, after_status;
module_param(before_status, uint, 0400);
module_param(off_status, uint, 0400);
module_param(after_status, uint, 0400);
static struct regmap *pmu;
static struct clk *bus;
static void __iomem *regions[2];
static u32 saved[ARRAY_SIZE(registers)];

static int secure_power(bool on)
{
	struct arm_smccc_res res;

	arm_smccc_smc(0x82000410, on ? 1 : 0, 0x1a410204, 2,
		      0, 0, 0, 0, &res);
	return (int)res.a0 ? -EIO : 0;
}

static int set_power(bool on, unsigned int *state)
{
	int ret;

	ret = regmap_update_bits(pmu, 0x2400, BIT(0), on ? BIT(0) : 0);
	if (ret)
		return ret;
	return regmap_read_poll_timeout(pmu, 0x2404, *state,
				       !!(*state & BIT(0)) == on, 50, 20000);
}

static int restore_power(void)
{
	unsigned int index;
	int ret;

	ret = set_power(true, &after_status);
	if (ret)
		return ret;
	ret = secure_power(true);
	if (ret)
		return ret;
	/* The domain is active and secure access is restored before MMIO. */
	for (index = 0; index < ARRAY_SIZE(registers); index++) {
		const struct saved_register *r = &registers[index];
		writel(saved[index], regions[r->region] + r->offset);
	}
	context_match = true;
	for (index = 0; index < ARRAY_SIZE(registers); index++) {
		const struct saved_register *r = &registers[index];
		if ((readl(regions[r->region] + r->offset) & r->mask) != saved[index]) {
			pr_err("pixel6a-csis-power: context differs at region %u offset 0x%x\n",
			       r->region, r->offset);
			context_match = false;
		}
	}
	return context_match ? 0 : -EUCLEAN;
}

static void release_inputs(void)
{
	if (regions[1])
		iounmap(regions[1]);
	if (regions[0])
		iounmap(regions[0]);
	clk_disable_unprepare(bus);
	clk_put(bus);
}


static struct generic_pm_domain domain = { .name = "pixel6a-csis-test" };
static bool domain_registered, provider_registered, driver_registered;
static bool node_ready, detached, pinned;
module_param(node_ready, bool, 0400);
module_param(detached, bool, 0400);
static int overlay_id;
static unsigned int power_on_count, power_off_count;
module_param(power_on_count, uint, 0400);
module_param(power_off_count, uint, 0400);
static struct device_node *provider_node;
static u32 initial[ARRAY_SIZE(registers)];
static DEFINE_MUTEX(node_lock);

static int save_context(void)
{
	unsigned int index, status;
	int ret = regmap_read(pmu, 0x2404, &status);

	if (ret || !(status & BIT(0)))
		return ret ?: -EHOSTDOWN;
	for (index = 0; index < ARRAY_SIZE(registers); index++) {
		const struct saved_register *r = &registers[index];
		saved[index] = readl(regions[r->region] + r->offset) & r->mask;
	}
	return 0;
}

static int domain_on(struct generic_pm_domain *unused)
{
	int ret = restore_power();
	if (!ret)
		power_on_count++;
	return ret;
}

static int domain_off(struct generic_pm_domain *unused)
{
	int ret, error;

	ret = save_context();
	if (ret)
		return ret;
	ret = secure_power(false);
	if (!ret)
		ret = set_power(false, &off_status);
	if (ret) {
		error = restore_power();
		if (error)
			pr_err("pixel6a-csis-node: power error restore failed (%d)\n", error);
	}
	if (!ret)
		power_off_count++;
	return ret;
}

static int domain_probe(struct platform_device *pdev)
{
	int ret;

	if (domain_registered)
		return -EBUSY;
	domain.power_on = domain_on;
	domain.power_off = domain_off;
	ret = pm_genpd_init(&domain, NULL, false);
	if (ret)
		return ret;
	domain_registered = true;
	ret = of_genpd_add_provider_simple(pdev->dev.of_node, &domain);
	if (ret) {
		pm_genpd_remove(&domain);
		domain_registered = false;
		return ret;
	}
	provider_registered = true;
	provider_node = of_node_get(pdev->dev.of_node);
	return 0;
}

static void domain_remove(struct platform_device *pdev)
{
	int ret;

	if (provider_registered) {
		of_genpd_del_provider(pdev->dev.of_node);
		provider_registered = false;
		of_node_put(provider_node);
		provider_node = NULL;
	}
	ret = pm_genpd_remove(&domain);
	if (ret)
		test_error = ret;
	else
		domain_registered = false;
}

static const struct of_device_id domain_match[] = {
	{ .compatible = "google,gs101-csis-test-domain" }, { }
};
static struct platform_driver domain_driver = {
	.probe = domain_probe,
	.remove = domain_remove,
	.driver = { .name = "pixel6a-csis-test-domain", .of_match_table = domain_match }
};

static int detach_node(void)
{
	int ret;

	if (overlay_id) {
		ret = of_overlay_remove(&overlay_id);
		if (ret)
			return ret;
	}
	if (driver_registered) {
		platform_driver_unregister(&domain_driver);
		driver_registered = false;
	}
	if (domain_registered)
		return -EBUSY;
	memcpy(saved, initial, sizeof(saved));
	ret = restore_power();
	if (ret)
		return ret;
	restored = true;
	detached = true;
	node_ready = false;
	release_inputs();
	return 0;
}

static int sync_set(const char *value, const struct kernel_param *unused)
{
	bool requested;
	int ret = kstrtobool(value, &requested);

	if (ret || !requested)
		return ret ?: -EINVAL;
	mutex_lock(&node_lock);
	if (!pinned || !node_ready || !provider_node)
		ret = -EAGAIN;
	else
		of_genpd_sync_state(provider_node);
	mutex_unlock(&node_lock);
	return ret;
}
static const struct kernel_param_ops sync_ops = { .set = sync_set };
module_param_cb(sync, &sync_ops, NULL, 0200);

static int detach_set(const char *value, const struct kernel_param *unused)
{
	bool requested;
	int ret = kstrtobool(value, &requested);

	if (ret || !requested)
		return ret ?: -EINVAL;
	if (!pinned)
		return -EAGAIN;
	mutex_lock(&node_lock);
	if (detached) {
		ret = 0;
		goto out;
	}
	ret = detach_node();
	if (!ret && pinned) {
		pinned = false;
		module_put(THIS_MODULE);
	}
out:
	mutex_unlock(&node_lock);
	return ret;
}
static const struct kernel_param_ops detach_ops = { .set = detach_set };
module_param_cb(detach, &detach_ops, NULL, 0200);

static int __init pixel6a_csis_node_init(void)
{
	struct of_phandle_args args = { .args_count = 1 };
	int ret, cleanup;

	if (!enable || !of_machine_is_compatible("google,gs101-bluejay"))
		return -ENODEV;
	args.np = of_find_compatible_node(NULL, NULL, "google,gs101-csis");
	if (args.np) {
		of_node_put(args.np);
		return -EBUSY;
	}
	pmu = syscon_regmap_lookup_by_compatible("google,gs101-pmu");
	if (IS_ERR(pmu))
		return PTR_ERR(pmu);
	ret = regmap_read(pmu, 0x2404, &before_status);
	if (ret || !(before_status & BIT(0)))
		return ret ?: -EHOSTDOWN;
	args.np = of_find_compatible_node(NULL, NULL, "google,gs101-cmu-top");
	if (!args.np)
		return -ENODEV;
	args.args[0] = CLK_DOUT_CMU_CSIS_BUS;
	bus = of_clk_get_from_provider(&args);
	of_node_put(args.np);
	if (IS_ERR(bus))
		return PTR_ERR(bus);
	ret = clk_prepare_enable(bus);
	if (ret) {
		clk_put(bus);
		return ret;
	}
	regions[0] = ioremap(0x1a400000, 0x4000);
	regions[1] = ioremap(0x1a420000, 0x200);
	if (!regions[0] || !regions[1]) {
		ret = -ENOMEM;
		goto fail;
	}
	ret = save_context();
	if (ret)
		goto fail;
	memcpy(initial, saved, sizeof(initial));
	ret = platform_driver_register(&domain_driver);
	if (ret)
		goto fail;
	driver_registered = true;
	ret = of_overlay_fdt_apply(csis_fdt, sizeof(csis_fdt), &overlay_id, NULL);
	if (!ret && !provider_registered)
		ret = -ENODEV;
	if (ret) {
		test_error = ret;
		cleanup = detach_node();
		if (!cleanup)
			return ret;
		test_error = cleanup;
	} else {
		node_ready = true;
	}
	/* Detach must succeed before module removal can release the context. */
	__module_get(THIS_MODULE);
	pinned = true;
	return 0;
fail:
	release_inputs();
	return ret;
}
static void __exit pixel6a_csis_node_exit(void) { }
module_init(pixel6a_csis_node_init);
module_exit(pixel6a_csis_node_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Manual Bluejay CSI node and checked power domain");
