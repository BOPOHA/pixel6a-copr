// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/of.h>

#include "bluejay-bluetooth-speed.h"

static const char bt_node_path[] = "/soc@0/usi@175b00c0/serial@175b0000/bluetooth";
static int overlay_id;

static int __init pixel6a_bt_baud_probe_init(void)
{
	struct device_node *node;
	u32 speed;
	int ret;

	if (!of_machine_is_compatible("google,gs101-bluejay"))
		return -ENODEV;

	node = of_find_node_by_path(bt_node_path);
	if (!node)
		return -ENODEV;

	ret = of_property_read_u32(node, "max-speed", &speed);
	if (!ret && !of_device_is_compatible(node, "brcm,bcm4389-bt"))
		ret = -ENODEV;
	of_node_put(node);
	if (ret)
		return ret;
	if (speed != 115200)
		return -EBUSY;

	return of_overlay_fdt_apply(bluejay_bt_speed, sizeof(bluejay_bt_speed),
				    &overlay_id, NULL);
}

static void __exit pixel6a_bt_baud_probe_exit(void)
{
	int ret = of_overlay_remove(&overlay_id);

	if (ret)
		pr_err("Cannot restore the Bluejay Bluetooth speed (%d)\n", ret);
}

module_init(pixel6a_bt_baud_probe_init);
module_exit(pixel6a_bt_baud_probe_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Temporary Bluejay Bluetooth UART speed test");
