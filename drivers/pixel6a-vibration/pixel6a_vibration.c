// SPDX-License-Identifier: GPL-2.0-only
/* Identify CS40L26A. Do not enable its amplifier or boost converter. */
#include <linux/delay.h>
#include <linux/gpio/consumer.h>
#include <linux/gpio/machine.h>
#include <linux/i2c.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/platform_device.h>

static bool enable, power, restored;
module_param(enable, bool, 0400);
module_param(power, bool, 0400);
module_param(restored, bool, 0400);
MODULE_PARM_DESC(power, "Allow a reset pulse for the identification test");
static unsigned int device_id, revision, power_control;
module_param(device_id, uint, 0400);
module_param(revision, uint, 0400);
module_param(power_control, uint, 0400);

static struct gpiod_lookup_table pins = {
	.dev_id = "pixel6a-vibration-read",
	.table = {
		GPIO_LOOKUP("gpp24", 0, "reset", GPIO_ACTIVE_LOW),
		GPIO_LOOKUP("gpp24", 3, "trigger", GPIO_ACTIVE_HIGH),
		{ }
	}
};

struct adapter_search {
	struct device_node *node;
	struct i2c_adapter *adapter;
};

static int find_adapter(struct device *dev, void *data)
{
	struct adapter_search *search = data;
	struct i2c_adapter *adapter = i2c_verify_adapter(dev);

	if (!adapter || !dev->parent || dev->parent->of_node != search->node)
		return 0;
	/* The I2C scan holds the adapter lock. Keep a device reference only. */
	search->adapter = to_i2c_adapter(get_device(dev));
	return 1;
}

static int read_register(struct i2c_client *client, u32 reg, unsigned int *value)
{
	__be32 address = cpu_to_be32(reg), data;
	struct i2c_msg messages[] = {
		{ .addr = client->addr, .len = 4, .buf = (u8 *)&address },
		{ .addr = client->addr, .flags = I2C_M_RD, .len = 4, .buf = (u8 *)&data }
	};
	int ret = i2c_transfer(client->adapter, messages, ARRAY_SIZE(messages));

	if (ret != ARRAY_SIZE(messages))
		return ret < 0 ? ret : -EIO;
	*value = be32_to_cpu(data);
	return 0;
}

static int __init pixel6a_vibration_init(void)
{
	struct adapter_search search = { };
	struct platform_device *device;
	struct i2c_client *client;
	struct i2c_adapter *matched;
	struct gpio_desc *lines[2] = { };
	const char * const names[] = { "reset", "trigger" };
	int directions[2], values[2], ret, restore_ret = 0;
	bool changed = false, reset_output = false;
	size_t index;

	if (!enable || !of_machine_is_compatible("google,gs101-bluejay"))
		return -ENODEV;
	search.node = of_find_node_by_path("/soc@0/usi@109700c0/i2c@10970000");
	if (!search.node)
		return -ENODEV;
	i2c_for_each_dev(&search, find_adapter);
	matched = search.adapter;
	if (matched) {
		/* Get the adapter after the I2C scan releases its lock. */
		search.adapter = i2c_get_adapter(matched->nr);
		if (search.adapter && search.adapter != matched) {
			i2c_put_adapter(search.adapter);
			search.adapter = NULL;
		}
		put_device(&matched->dev);
	}
	of_node_put(search.node);
	if (!search.adapter)
		return -ENODEV;
	client = i2c_new_dummy_device(search.adapter, 0x43);
	if (IS_ERR(client)) {
		ret = PTR_ERR(client);
		goto put_adapter;
	}
	gpiod_add_lookup_table(&pins);
	device = platform_device_register_simple("pixel6a-vibration-read", -1, NULL, 0);
	if (IS_ERR(device)) {
		ret = PTR_ERR(device);
		goto remove_lookup;
	}
	for (index = 0; index < ARRAY_SIZE(lines); index++) {
		lines[index] = gpiod_get(&device->dev, names[index], GPIOD_ASIS);
		if (IS_ERR(lines[index])) {
			ret = PTR_ERR(lines[index]);
			lines[index] = NULL;
			goto release_lines;
		}
		directions[index] = gpiod_get_direction(lines[index]);
		values[index] = gpiod_get_value_cansleep(lines[index]);
		if (directions[index] < 0 || values[index] < 0) {
			ret = directions[index] < 0 ? directions[index] : values[index];
			goto release_lines;
		}
	}
	pr_info("pixel6a-vibration: directions=%d,%d values=%d,%d reset_test=%u\n",
		directions[0], directions[1], values[0], values[1], power);
	if (values[1]) {
		ret = -EBUSY;
		goto release_lines;
	}
	if (power) {
		/* Assert reset first. Keep the trigger low. Restore the saved state. */
		changed = true;
		ret = gpiod_direction_output(lines[1], 0);
		if (ret)
			goto restore_lines;
		ret = gpiod_direction_output(lines[0], 1);
		if (ret)
			goto restore_lines;
		reset_output = true;
		usleep_range(1500, 1600);
		gpiod_set_value_cansleep(lines[0], 0);
		usleep_range(6000, 6100);
	}
	ret = read_register(client, 0x00000000, &device_id);
	if (!ret && (device_id & 0xffffff) != 0x40a260)
		ret = -ENODEV;
	if (!ret)
		ret = read_register(client, 0x00000004, &revision);
	if (!ret && (revision & 0xff) != 0xa1 && (revision & 0xff) != 0xb0)
		ret = -ENODEV;
	if (!ret)
		ret = read_register(client, 0x00002014, &power_control);
	if (!ret && (power_control & BIT(0)))
		ret = -EBUSY;
restore_lines:
	if (changed) {
		/* Assert reset before the GPIO direction is restored. */
		if (reset_output) {
			gpiod_set_value_cansleep(lines[0], 1);
			usleep_range(1500, 1600);
		}
		for (index = 0; index < ARRAY_SIZE(lines); index++) {
			int error = directions[index] ? gpiod_direction_input(lines[index]) :
				gpiod_direction_output(lines[index], values[index]);
			if (error && !restore_ret)
				restore_ret = error;
		}
	}
	for (index = 0; index < ARRAY_SIZE(lines); index++) {
		if (gpiod_get_direction(lines[index]) != directions[index] ||
		    (!directions[index] &&
		     gpiod_get_value_cansleep(lines[index]) != values[index]))
			restore_ret = restore_ret ? restore_ret : -EIO;
	}
	restored = !restore_ret;
	if (!ret && restore_ret)
		ret = restore_ret;
	pr_info("pixel6a-vibration: id=%#x revision=%#x power=%#x restored=%u result=%d\n",
		device_id, revision, power_control, restored, ret);
release_lines:
	for (index = 0; index < ARRAY_SIZE(lines); index++)
		if (lines[index])
			gpiod_put(lines[index]);
	platform_device_unregister(device);
remove_lookup:
	gpiod_remove_lookup_table(&pins);
	i2c_unregister_device(client);
put_adapter:
	i2c_put_adapter(search.adapter);
	return ret;
}

static void __exit pixel6a_vibration_exit(void) { }
module_init(pixel6a_vibration_init);
module_exit(pixel6a_vibration_exit);
MODULE_DESCRIPTION("Manual CS40L26A identification test with output disabled");
MODULE_LICENSE("GPL");
