// SPDX-License-Identifier: GPL-2.0-only
/* Add the CS40L26A node for a manual Bluejay test. */
#include <linux/gpio/consumer.h>
#include <linux/gpio/machine.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/platform_device.h>
#include "vibration-fdt.h"

static bool enable;
module_param(enable, bool, 0400);
static int overlay_id;
static int directions[2], values[2];
static struct platform_device *device;
static const char * const names[] = { "reset", "trigger" };
static struct gpiod_lookup_table pins = {
	.dev_id = "pixel6a-vibration-state",
	.table = {
		GPIO_LOOKUP("gpp24", 0, "reset", GPIO_ACTIVE_LOW),
		GPIO_LOOKUP("gpp24", 3, "trigger", GPIO_ACTIVE_HIGH),
		{ }
	}
};

static int snapshot(void)
{
	struct gpio_desc *line;
	unsigned int index;
	int ret;

	for (index = 0; index < ARRAY_SIZE(names); index++) {
		line = gpiod_get(&device->dev, names[index], GPIOD_ASIS);
		if (IS_ERR(line))
			return PTR_ERR(line);
		directions[index] = gpiod_get_direction(line);
		values[index] = gpiod_get_value_cansleep(line);
		gpiod_put(line);
		if (directions[index] < 0 || values[index] < 0)
			return directions[index] < 0 ? directions[index] : values[index];
	}
	/* The native probe asserts reset before it loads firmware. */
	ret = values[1] == 0 ? 0 : -EBUSY;
	pr_info("pixel6a-vibration-node: directions=%d,%d values=%d,%d result=%d\n",
		directions[0], directions[1], values[0], values[1], ret);
	return ret;
}

static int restore(void)
{
	struct gpio_desc *line;
	unsigned int index;
	int ret = 0, error;

	for (index = 0; index < ARRAY_SIZE(names); index++) {
		line = gpiod_get(&device->dev, names[index], GPIOD_ASIS);
		if (IS_ERR(line)) {
			if (!ret)
				ret = PTR_ERR(line);
			continue;
		}
		error = directions[index] ? gpiod_direction_input(line) :
			gpiod_direction_output(line, values[index]);
		if (!error && (gpiod_get_direction(line) != directions[index] ||
		    (!directions[index] && gpiod_get_value_cansleep(line) != values[index])))
			error = -EIO;
		if (error && !ret)
			ret = error;
		gpiod_put(line);
	}
	pr_info("pixel6a-vibration-node: GPIO restore result=%d\n", ret);
	return ret;
}

static int __init pixel6a_vibration_node_init(void)
{
	struct device_node *parent, *child;
	int ret;

	if (!enable || !of_machine_is_compatible("google,gs101-bluejay"))
		return -ENODEV;
	parent = of_find_node_by_path("/soc@0/usi@109700c0/i2c@10970000");
	if (!parent)
		return -ENODEV;
	ret = of_device_is_available(parent) ? 0 : -ENODEV;
	for_each_child_of_node(parent, child) {
		u32 address;

		if (!of_property_read_u32(child, "reg", &address) && address == 0x43 &&
		    of_device_is_available(child)) {
			ret = -EBUSY;
			of_node_put(child);
			break;
		}
	}
	of_node_put(parent);
	if (ret)
		return ret;
	gpiod_add_lookup_table(&pins);
	device = platform_device_register_simple("pixel6a-vibration-state", -1, NULL, 0);
	if (IS_ERR(device)) {
		ret = PTR_ERR(device);
		goto remove_lookup;
	}
	ret = snapshot();
	if (!ret)
		ret = of_overlay_fdt_apply(vibration_fdt, sizeof(vibration_fdt), &overlay_id, NULL);
	if (!ret)
		return 0;
	platform_device_unregister(device);
remove_lookup:
	gpiod_remove_lookup_table(&pins);
	return ret;
}

static void __exit pixel6a_vibration_node_exit(void)
{
	int ret = of_overlay_remove(&overlay_id);

	if (!ret)
		ret = restore();
	WARN_ON(ret);
	platform_device_unregister(device);
	gpiod_remove_lookup_table(&pins);
}
module_init(pixel6a_vibration_node_init);
module_exit(pixel6a_vibration_node_exit);
MODULE_DESCRIPTION("Manual Bluejay CS40L26A node with GPIO state checks");
MODULE_LICENSE("GPL");
