// SPDX-License-Identifier: GPL-2.0-only
/* Read Bluejay camera clocks. Do not change a clock or a PLL. */
#include <linux/clk.h>
#include <linux/clk-provider.h>
#include <linux/module.h>
#include <linux/of.h>
#include <dt-bindings/clock/google,gs101.h>

static bool enable;
module_param(enable, bool, 0400);
MODULE_PARM_DESC(enable, "Allow the manual clock read test");

static unsigned long rates[3], rounded_24m[3], rounded_19m2[3];
module_param_array(rates, ulong, NULL, 0400);
module_param_array(rounded_24m, ulong, NULL, 0400);
module_param_array(rounded_19m2, ulong, NULL, 0400);

static int read_clock(struct device_node *node, unsigned int index)
{
	struct of_phandle_args args = { .np = node, .args_count = 1 };
	struct clk *output, *mux;
	struct clk_hw *hardware, *parent;
	unsigned int n;
	long rounded;
	int ret = 0;

	args.args[0] = CLK_DOUT_CMU_CIS_CLK0 + index;
	output = of_clk_get_from_provider(&args);
	if (IS_ERR(output))
		return PTR_ERR(output);
	if (!__clk_get_hw(output)) {
		ret = -ENODEV;
		goto put_output;
	}
	rates[index] = clk_get_rate(output);
	rounded = clk_round_rate(output, 24000000);
	if (rounded < 0) {
		ret = rounded;
		goto put_output;
	}
	rounded_24m[index] = rounded;
	rounded = clk_round_rate(output, 19200000);
	if (rounded < 0) {
		ret = rounded;
		goto put_output;
	}
	rounded_19m2[index] = rounded;
	pr_info("pixel6a-camera-clock: CIS%u rate=%lu round24M=%lu round19M2=%lu\n",
		index, rates[index], rounded_24m[index], rounded_19m2[index]);

	args.args[0] = CLK_MOUT_CMU_CIS_CLK0 + index;
	mux = of_clk_get_from_provider(&args);
	if (IS_ERR(mux)) {
		ret = PTR_ERR(mux);
		goto put_output;
	}
	hardware = __clk_get_hw(mux);
	if (!hardware) {
		ret = -ENODEV;
		goto put_mux;
	}
	for (n = 0; n < clk_hw_get_num_parents(hardware); n++) {
		parent = clk_hw_get_parent_by_index(hardware, n);
		if (parent)
			pr_info("pixel6a-camera-clock: CIS%u parent=%s rate=%lu\n",
				index, clk_hw_get_name(parent), clk_hw_get_rate(parent));
	}
put_mux:
	clk_put(mux);
put_output:
	clk_put(output);
	return ret;
}

static int __init camera_clock_init(void)
{
	struct device_node *node;
	unsigned int index;
	int ret = 0;

	if (!enable || !of_machine_is_compatible("google,gs101-bluejay"))
		return -ENODEV;
	node = of_find_compatible_node(NULL, NULL, "google,gs101-cmu-top");
	if (!node)
		return -ENODEV;
	for (index = 0; index < ARRAY_SIZE(rates); index++) {
		ret = read_clock(node, index);
		if (ret)
			break;
	}
	of_node_put(node);
	return ret;
}

static void __exit camera_clock_exit(void) { }
module_init(camera_clock_init);
module_exit(camera_clock_exit);
MODULE_DESCRIPTION("Manual read-only Pixel 6a camera clock test");
MODULE_LICENSE("GPL");
