// SPDX-License-Identifier: GPL-2.0-only
/* Add the dedicated SPI5 test node only on explicit module loading. */
#include <linux/module.h>
#include <linux/of.h>
#include "gnss-fdt.h"

static bool enable;
module_param(enable, bool, 0400);
static int overlay_id;

static int __init pixel6a_gnss_node_init(void)
{
	const char * const paths[] = {
		"/soc@0/usi@109400c0",
		"/soc@0/usi@109400c0/i2c@10940000",
		"/soc@0/usi@109400c0/serial@10940000",
		"/soc@0/usi@109400c0/spi@10940000"
	};
	struct device_node *node;
	unsigned int index;
	bool active;

	if (!enable || !of_machine_is_compatible("google,gs101-bluejay"))
		return -ENODEV;
	for (index = 0; index < ARRAY_SIZE(paths); index++) {
		node = of_find_node_by_path(paths[index]);
		if (!node)
			return -ENODEV;
		active = of_device_is_available(node);
		of_node_put(node);
		if (active)
			return -EBUSY;
	}
	return of_overlay_fdt_apply(gnss_fdt, sizeof(gnss_fdt), &overlay_id, NULL);
}

static void __exit pixel6a_gnss_node_exit(void)
{
	WARN_ON(of_overlay_remove(&overlay_id));
}
module_init(pixel6a_gnss_node_init);
module_exit(pixel6a_gnss_node_exit);
MODULE_DESCRIPTION("Manual Bluejay SPI5 GNSS test node");
MODULE_LICENSE("GPL");
