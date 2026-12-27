/* SPDX-License-Identifier: GPL-2.0-only */
/* Keep manual modem overlays until the next reboot. */
#include <linux/firmware.h>
#include <linux/device.h>
#include <linux/module.h>
#include <linux/of.h>

#ifndef MODEM_REQUIRE_HSI1
#define MODEM_REQUIRE_HSI1 1
#endif

static bool enable;
module_param(enable, bool, 0400);
static int overlay_id;

static int __init pixel6a_modem_node_init(void)
{
	const struct firmware *fw;
	struct device *dev;
	struct device_node *node;
	int ret;

	if (!enable || !of_machine_is_compatible("google,gs101-bluejay"))
		return -ENODEV;
	if (MODEM_REQUIRE_HSI1) {
		node = of_find_node_by_path("/soc@0/clock-controller@11800000");
		if (!node)
			return -ENODEV;
		ret = of_device_is_compatible(node, "google,gs101-cmu-hsi1");
		of_node_put(node);
		if (!ret)
			return -ENODEV;
	}
	dev = root_device_register(KBUILD_MODNAME);
	if (IS_ERR(dev))
		return PTR_ERR(dev);
	ret = request_firmware_direct(&fw, MODEM_OVERLAY_FILE, dev);
	if (ret) {
		root_device_unregister(dev);
		return ret;
	}
	ret = of_overlay_fdt_apply(fw->data, fw->size, &overlay_id, NULL);
	release_firmware(fw);
	root_device_unregister(dev);
	return ret;
}
module_init(pixel6a_modem_node_init);
MODULE_DESCRIPTION("Manual Bluejay modem test nodes with reboot recovery");
MODULE_LICENSE("GPL");
