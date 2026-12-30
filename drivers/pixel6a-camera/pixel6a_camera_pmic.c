// SPDX-License-Identifier: GPL-2.0-only
/* Use checked camera power and clock control. Keep voltage and OTP unchanged. */
#include <linux/delay.h>
#include <linux/pinctrl/consumer.h>
#include <linux/pinctrl/machine.h>
#include <linux/clk.h>
#include <linux/clk-provider.h>
#include <linux/regulator/consumer.h>
#include <dt-bindings/clock/google,gs101.h>
#include "front-fdt.h"
#include <linux/gpio/consumer.h>
#include <linux/gpio/machine.h>
#include <linux/i2c.h>
#include <linux/mfd/samsung/core.h>
#include <linux/mfd/samsung/s2mpg11.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/platform_device.h>
#include <linux/regmap.h>

static bool enable, identify;
static unsigned int sensor_id;
module_param(identify, bool, 0400);
module_param(sensor_id, uint, 0400);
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
		GPIO_LOOKUP("gpp4", 2, "reset", GPIO_ACTIVE_HIGH),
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


/* The only PMIC write is the checked LDO output enable register. */
static int write_matrix(struct i2c_client *client, u8 value)
{
	u8 data[] = { 0x11, 0x0d, value };
	int ret;
	u8 check;

	if (value != 0 && value != 2 && value != 0x12)
		return -EINVAL;
	ret = i2c_master_send(client, data, sizeof(data));
	if (ret != sizeof(data))
		return ret < 0 ? ret : -EIO;
	ret = read_byte(client, 0x110d, &check);
	return ret ? ret : check == value ? 0 : -EIO;
}

/* Restore the saved clock and I2C pin values after the manual test. */
static unsigned long mclk_on[] = { 2, (1U << 8) | 3 };
static unsigned long restore_mclk[6], restore_scl[6], restore_sda[6];
static int restore_mclk_count, restore_scl_count, restore_sda_count;
module_param_array(restore_mclk, ulong, &restore_mclk_count, 0400);
module_param_array(restore_scl, ulong, &restore_scl_count, 0400);
module_param_array(restore_sda, ulong, &restore_sda_count, 0400);

/* Require saved pin values from the manual test script. */
static bool valid_restore(const unsigned long *values, int count)
{
    unsigned int index;
    const unsigned int masks[] = { 0xf, 1, 3, 3, 3, 3 };

    if (count != 6)
        return false;
    for (index = 0; index < 6; index++)
        if ((values[index] & 0xff) != index ||
            (values[index] >> 8) > masks[index])
            return false;
    return true;
}
static struct pinctrl_map mclk_maps[] = {
    PIN_MAP_MUX_GROUP("pixel6a-camera-pmic", "camera-clock-on",
        "10840000.pinctrl", "gpp5-0",
        "sensor-mclk2-fn-pins"),
    PIN_MAP_CONFIGS_PIN("pixel6a-camera-pmic", "camera-clock-on",
        "10840000.pinctrl", "gpp5-0", mclk_on),
    PIN_MAP_CONFIGS_PIN("pixel6a-camera-pmic", "camera-clock-off",
        "10840000.pinctrl", "gpp5-0", restore_mclk),
    PIN_MAP_CONFIGS_PIN("pixel6a-camera-pmic", "camera-clock-off",
        "10840000.pinctrl", "gpp4-0", restore_scl),
    PIN_MAP_CONFIGS_PIN("pixel6a-camera-pmic", "camera-clock-off",
        "10840000.pinctrl", "gpp4-1", restore_sda),
};

static int identify_front(struct i2c_client *pmic, struct device *dev)
{
	const char * const paths[] = {
		"/soc@0/usi@109100c0", "/soc@0/usi@109100c0/i2c@10910000",
		"/soc@0/usi@109100c0/serial@10910000", "/soc@0/usi@109100c0/spi@10910000"
	};
	struct gpio_desc *reset = NULL;
	struct pinctrl *control = NULL;
	struct pinctrl_state *active = NULL, *off = NULL;
	bool maps_added = false, pins_changed = false;
	struct regulator *io = NULL;
	struct i2c_adapter *adapter = NULL;
	struct i2c_client *sensor = NULL;
	struct device_node *node;
	struct of_phandle_args args = { .args_count = 1 };
	struct clk *clock = NULL;
	int ret = 0, error, overlay_id = 0, direction = -1, value = -1, io_before = -1;
	bool io_enabled = false, clock_enabled = false, reset_changed = false;
	u8 address[] = { 0, 0x16 }, data[2], avdd_status, dvdd_status;
	unsigned int index;

	if (!valid_restore(restore_mclk, restore_mclk_count) ||
	    !valid_restore(restore_scl, restore_scl_count) ||
	    !valid_restore(restore_sda, restore_sda_count))
		return -EINVAL;
	/* These factory settings give 3.05 V and 1.10 V on Bluejay. */
	if (vsel[1] != 130 || range12[1] != 1 || vsel[4] != 140 || bypass56[0])
		return -EINVAL;
	for (index = 0; index < ARRAY_SIZE(paths); index++) {
		node = of_find_node_by_path(paths[index]);
		if (!node)
			return -ENODEV;
		ret = of_device_is_available(node) ? -EBUSY : 0;
		of_node_put(node);
		if (ret)
			return ret;
	}
	reset = gpiod_get(dev, "reset", GPIOD_ASIS);
	if (IS_ERR(reset))
		return PTR_ERR(reset);
	direction = gpiod_get_direction(reset);
	value = gpiod_get_value_cansleep(reset);
	if (direction < 0 || value != 0) {
		ret = direction < 0 ? direction : -EBUSY;
		goto cleanup;
	}
	io = regulator_get_optional(dev, "ldo15s");
	if (IS_ERR(io)) {
		ret = PTR_ERR(io);
		io = NULL;
		goto cleanup;
	}
	io_before = regulator_is_enabled(io);
	if (io_before != 0 || regulator_get_voltage(io) != 1800000) {
		ret = -EBUSY;
		goto cleanup;
	}
	node = of_find_compatible_node(NULL, NULL, "google,gs101-cmu-top");
	if (!node) {
		ret = -ENODEV;
		goto cleanup;
	}
	args.np = node;
	args.args[0] = CLK_GOUT_CMU_CIS_CLK1;
	clock = of_clk_get_from_provider(&args);
	of_node_put(node);
	if (IS_ERR(clock)) {
		ret = PTR_ERR(clock);
		clock = NULL;
		goto cleanup;
	}
	if (clk_get_rate(clock) != 24576000) {
		ret = -EINVAL;
		goto cleanup;
	}
	ret = pinctrl_register_mappings(mclk_maps, ARRAY_SIZE(mclk_maps));
	if (ret)
		goto cleanup;
	maps_added = true;
	control = pinctrl_get(dev);
	if (IS_ERR(control)) {
		ret = PTR_ERR(control);
		control = NULL;
		goto cleanup;
	}
	active = pinctrl_lookup_state(control, "camera-clock-on");
	off = pinctrl_lookup_state(control, "camera-clock-off");
	if (IS_ERR(active) || IS_ERR(off)) {
		ret = IS_ERR(active) ? PTR_ERR(active) : PTR_ERR(off);
		goto cleanup;
	}
	ret = gpiod_direction_output(reset, 0);
	if (ret)
		goto cleanup;
	reset_changed = true;
	ret = regulator_enable(io);
	if (ret)
		goto cleanup;
	io_enabled = true;
	usleep_range(1000, 2000);
	ret = write_matrix(pmic, 2);
	if (ret)
		goto cleanup;
	usleep_range(1000, 2000);
	ret = write_matrix(pmic, 0x12);
	if (ret)
		goto cleanup;
	usleep_range(1000, 2000);
	ret = clk_prepare_enable(clock);
	if (ret)
		goto cleanup;
	clock_enabled = true;
	pins_changed = true;
	ret = pinctrl_select_state(control, active);
	if (ret)
		goto cleanup;
	usleep_range(1000, 2000);
	gpiod_set_value_cansleep(reset, 1);
	usleep_range(10000, 11000);
	ret = read_byte(pmic, 0x22c1, &avdd_status);
	if (ret)
		goto cleanup;
	ret = read_byte(pmic, 0x27c1, &dvdd_status);
	if (ret)
		goto cleanup;
	pr_info("pixel6a-camera: AVDD status=0x%02x DVDD status=0x%02x clock=%lu reset=%d\n",
		avdd_status, dvdd_status, clk_get_rate(clock), gpiod_get_value_cansleep(reset));
	if (!(avdd_status & BIT(1)) || !(dvdd_status & BIT(1))) {
		ret = -EIO;
		goto cleanup;
	}
	ret = of_overlay_fdt_apply(front_fdt, sizeof(front_fdt), &overlay_id, NULL);
	if (ret)
		goto cleanup;
	node = of_find_node_by_path(paths[1]);
	if (!node) {
		ret = -ENODEV;
		goto cleanup;
	}
	for (index = 0; index < 20; index++) {
		adapter = of_get_i2c_adapter_by_node(node);
		if (adapter)
			break;
		msleep(10);
	}
	of_node_put(node);
	if (!adapter) {
		ret = -ENODEV;
		goto cleanup;
	}
	sensor = i2c_new_dummy_device(adapter, 0x1a);
	if (IS_ERR(sensor)) {
		ret = PTR_ERR(sensor);
		sensor = NULL;
		goto cleanup;
	}
	{
		struct i2c_msg messages[] = {
			{ .addr = sensor->addr, .len = 2, .buf = address },
			{ .addr = sensor->addr, .flags = I2C_M_RD, .len = 2, .buf = data }
		};
		ret = i2c_transfer(adapter, messages, ARRAY_SIZE(messages));
		if (ret == ARRAY_SIZE(messages)) {
			sensor_id = (data[0] << 8) | data[1];
			ret = sensor_id == 0x0355 ? 0 : -ENODEV;
		} else {
			ret = ret < 0 ? ret : -EIO;
		}
	}
cleanup:
	if (sensor)
		i2c_unregister_device(sensor);
	if (adapter)
		i2c_put_adapter(adapter);
	if (overlay_id) {
		error = of_overlay_remove(&overlay_id);
		if (error && !ret)
			ret = error;
	}
	if (reset_changed)
		gpiod_set_value_cansleep(reset, 0);
	if (clock_enabled)
		clk_disable_unprepare(clock);
	if (pins_changed) {
		error = pinctrl_select_state(control, off);
		if (error && !ret)
			ret = error;
	}
	if (control)
		pinctrl_put(control);
	if (maps_added)
		pinctrl_unregister_mappings(mclk_maps);
	if (io_enabled) {
		error = write_matrix(pmic, 2);
		if (error && !ret)
			ret = error;
		usleep_range(1000, 2000);
		error = write_matrix(pmic, 0);
		if (error && !ret)
			ret = error;
		usleep_range(1000, 2000);
		error = regulator_disable(io);
		if (error && !ret)
			ret = error;
		if (regulator_is_enabled(io) != io_before)
			ret = ret ? ret : -EIO;
	}
	if (reset_changed) {
		error = direction ? gpiod_direction_input(reset) : gpiod_direction_output(reset, value);
		if (error && !ret)
			ret = error;
	}
	if (clock)
		clk_put(clock);
	if (io)
		regulator_put(io);
	gpiod_put(reset);
	pr_info("pixel6a-camera: front sensor ID=0x%04x result=%d\n", sensor_id, ret);
	return ret;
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
	if (identify)
		ret = identify_front(client, &device->dev);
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
