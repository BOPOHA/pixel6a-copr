// SPDX-License-Identifier: GPL-2.0-only
/* Use the stock PMIC GPIO sequence. Do not write an LDO or OTP register. */
#include <linux/delay.h>
#include <linux/gpio/consumer.h>
#include <linux/gpio/machine.h>
#include <linux/i2c.h>
#include <linux/mfd/samsung/core.h>
#include <linux/mfd/samsung/s2mpg11.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/platform_device.h>
#include <linux/regmap.h>

static bool enable;
module_param(enable, bool, 0400);
MODULE_PARM_DESC(enable, "Allow the manual PMIC power and read test");
static bool restored;
module_param(restored, bool, 0400);
static unsigned int matrix, output_after, direction_after;
module_param(matrix, uint, 0400);
module_param(output_after, uint, 0400);
module_param(direction_after, uint, 0400);
static unsigned int vsel[7], minv[7], maxv[7], range12[2], bypass56[2];
module_param_array(vsel, uint, NULL, 0400);
module_param_array(minv, uint, NULL, 0400);
module_param_array(maxv, uint, NULL, 0400);
module_param_array(range12, uint, NULL, 0400);
module_param_array(bypass56, uint, NULL, 0400);


static struct gpiod_lookup_table pins = {
	.dev_id = "pixel6a-camera-pmic",
	.table = {
		GPIO_LOOKUP("s2mpg11-gpio", 1, "boost", GPIO_ACTIVE_HIGH),
		GPIO_LOOKUP("s2mpg11-gpio", 3, "buck", GPIO_ACTIVE_HIGH),
		GPIO_LOOKUP("s2mpg11-gpio", 0, "cs", GPIO_ACTIVE_HIGH),
		{ }
	}
};

static int read_byte(struct i2c_client *client, u16 reg, u8 *value)
{
	u8 address[] = { reg >> 8, reg & 0xff };
	struct i2c_msg messages[] = {
		{ .addr = client->addr, .len = 2, .buf = address },
		{ .addr = client->addr, .flags = I2C_M_RD, .len = 1, .buf = value }
	};
	int ret = i2c_transfer(client->adapter, messages, ARRAY_SIZE(messages));

	return ret == ARRAY_SIZE(messages) ? 0 : ret < 0 ? ret : -EIO;
}


static int read_state(struct sec_pmic_dev *pmic, unsigned int *out,
		      unsigned int *direction)
{
	int ret = regmap_read(pmic->regmap_pmic, S2MPG11_PMIC_GPIO_CTRL2, out);

	if (ret)
		return ret;
	return regmap_read(pmic->regmap_pmic, S2MPG11_PMIC_GPIO_CTRL3, direction);
}

static int __init camera_pmic_init(void)
{
	/* Addresses come from the pinned Google SLG51000 header. */
	const u16 registers[] = {
		0x1105, 0x1106, 0x1107, 0x1115, 0x1117,
		0x2200, 0x2260, 0x2261, 0x2264,
		0x2700, 0x2760, 0x2761, 0x3100
	};
	const char * const names[] = { "boost", "buck", "cs" };
	const u16 ldo_base[] = { 0x2000, 0x2200, 0x2300, 0x2500,
				 0x2700, 0x2900, 0x3100 };
	struct gpio_desc *lines[3] = { };
	struct device *gpio_device;
	struct sec_pmic_dev *pmic;
	struct device_node *node;
	struct i2c_adapter *adapter;
	struct i2c_client *client;
	struct platform_device *device;
	unsigned int output_before, direction_before;
	bool powered = false;
	u8 value;
	int ret, state_ret;
	size_t index;

	if (!enable || !of_machine_is_compatible("google,gs101-bluejay"))
		return -ENODEV;
	gpio_device = bus_find_device_by_name(&platform_bus_type, NULL, "s2mpg11-gpio");
	if (!gpio_device)
		return -ENODEV;
	pmic = gpio_device->parent ? dev_get_drvdata(gpio_device->parent) : NULL;
	if (!pmic || !pmic->regmap_pmic) {
		ret = -ENODEV;
		goto put_gpio_device;
	}
	ret = read_state(pmic, &output_before, &direction_before);
	if (ret)
		goto put_gpio_device;
	if (output_before != 0 || direction_before != 63) {
		ret = -EBUSY;
		goto put_gpio_device;
	}

	/* Native adapter 2 is the stock hsi2c_7 controller. Check its node. */
	adapter = i2c_get_adapter(2);
	if (!adapter) {
		ret = -ENODEV;
		goto put_gpio_device;
	}
	node = of_find_node_by_path("/soc@0/usi@109600c0/i2c@10960000");
	if (!node || !adapter->dev.parent || adapter->dev.parent->of_node != node) {
		of_node_put(node);
		ret = -ENODEV;
		goto put_adapter;
	}
	of_node_put(node);
	/* This reserves the address and fails if another client owns it. */
	client = i2c_new_dummy_device(adapter, 0x75);
	if (IS_ERR(client)) {
		ret = PTR_ERR(client);
		goto put_adapter;
	}
	gpiod_add_lookup_table(&pins);
	device = platform_device_register_simple("pixel6a-camera-pmic", -1, NULL, 0);
	if (IS_ERR(device)) {
		ret = PTR_ERR(device);
		goto remove_lookup;
	}
	/* All lines must already be outputs. Do not change their direction. */
	for (index = 0; index < ARRAY_SIZE(lines); index++) {
		lines[index] = gpiod_get(&device->dev, names[index], GPIOD_ASIS);
		if (IS_ERR(lines[index])) {
			ret = PTR_ERR(lines[index]);
			lines[index] = NULL;
			goto power_off;
		}
		ret = gpiod_get_direction(lines[index]);
		if (ret) {
			ret = ret < 0 ? ret : -EBUSY;
			goto power_off;
		}
	}
	ret = read_state(pmic, &output_after, &direction_after);
	if (ret)
		goto power_off;
	if (output_after != output_before || direction_after != direction_before) {
		ret = -EBUSY;
		goto power_off;
	}
	powered = true;
	gpiod_set_value_cansleep(lines[0], 1);
	usleep_range(2000, 2020);
	gpiod_set_value_cansleep(lines[1], 1);
	usleep_range(2000, 2020);
	gpiod_set_value_cansleep(lines[2], 1);
	usleep_range(10000, 11000);
	/* Check that all seven LDO outputs are off before other reads. */
	ret = read_byte(client, 0x110d, &value);
	if (ret)
		goto power_off;
	matrix = value;
	if (matrix != 0) {
		ret = -EBUSY;
		goto power_off;
	}
	/* Read the factory voltage settings. Keep all LDO outputs off. */
	for (index = 0; index < ARRAY_SIZE(ldo_base); index++) {
		ret = read_byte(client, ldo_base[index], &value);
		if (ret)
			goto power_off;
		vsel[index] = value;
		ret = read_byte(client, ldo_base[index] + 0x60, &value);
		if (ret)
			goto power_off;
		minv[index] = value;
		ret = read_byte(client, ldo_base[index] + 0x61, &value);
		if (ret)
			goto power_off;
		maxv[index] = value;
		if (index < 2) {
			ret = read_byte(client, ldo_base[index] + 0x64, &value);
			if (ret)
				goto power_off;
			range12[index] = value & 1;
		} else if (index == 4 || index == 5) {
			ret = read_byte(client, ldo_base[index] + 0x63, &value);
			if (ret)
				goto power_off;
			bypass56[index - 4] = value & 1;
		}
	}

	for (index = 0; index < ARRAY_SIZE(registers); index++) {
		ret = read_byte(client, registers[index], &value);
		if (ret)
			goto power_off;
		pr_info("pixel6a-camera-pmic: register=0x%04x value=0x%02x\n",
			registers[index], value);
	}
power_off:
	for (index = ARRAY_SIZE(lines); index-- > 0;) {
		if (!lines[index])
			continue;
		if (powered) {
			gpiod_set_value_cansleep(lines[index], 0);
			if (index == 2)
				usleep_range(10000, 10020);
			else
				usleep_range(1000, 1020);
		}
		gpiod_put(lines[index]);
	}
	platform_device_unregister(device);
remove_lookup:
	gpiod_remove_lookup_table(&pins);
	i2c_unregister_device(client);
	state_ret = read_state(pmic, &output_after, &direction_after);
	restored = !state_ret && output_after == output_before &&
		   direction_after == direction_before;
	pr_info("pixel6a-camera-pmic: restored=%u output=%u direction=%u result=%d\n",
		restored, output_after, direction_after, ret);
	if (!restored && !ret)
		ret = state_ret ? state_ret : -EIO;
put_adapter:
	i2c_put_adapter(adapter);
put_gpio_device:
	put_device(gpio_device);
	return ret;
}

static void __exit camera_pmic_exit(void) { }
module_init(camera_pmic_init);
module_exit(camera_pmic_exit);
MODULE_DESCRIPTION("Manual Pixel 6a camera PMIC power and read test");
MODULE_LICENSE("GPL");
