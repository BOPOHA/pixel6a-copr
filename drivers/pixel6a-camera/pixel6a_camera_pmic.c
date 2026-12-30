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
#include "front-stream-fdt.h"
#include "front-auto-stream-fdt.h"
#include "rear386-stream-fdt.h"
#include "rear363-stream-fdt.h"
#include "rear363-auto-stream-fdt.h"
#include <linux/regulator/driver.h>
#include <linux/regulator/of_regulator.h>
#include <linux/regulator/machine.h>
static bool automatic_front, automatic_main, automatic_all, startup, startup_active, startup_detaching;
module_param(startup, bool, 0400);
module_param(startup_active, bool, 0400);
MODULE_PARM_DESC(startup, "Keep the native camera registered with idle power off");
static DEFINE_MUTEX(startup_lock);
module_param(automatic_front, bool, 0400);
MODULE_PARM_DESC(automatic_front, "Use native front sensor supply and reset control");
module_param(automatic_main, bool, 0400);
MODULE_PARM_DESC(automatic_main, "Use native main sensor supply and reset control");
module_param(automatic_all, bool, 0400);
MODULE_PARM_DESC(automatic_all, "Register front and main sensors with native power control");
static bool native_mode(void) { return automatic_front || automatic_main || automatic_all; }
static unsigned int pattern_test;
module_param(pattern_test, uint, 0400);
extern int pixel6a_csis_pattern_test(unsigned int action);
#include "rear386-fdt.h"
#include "rear363-fdt.h"
#include <linux/gpio/consumer.h>
#include <linux/gpio/machine.h>
#include <linux/i2c.h>
#include <linux/mfd/samsung/core.h>
#include <linux/mfd/samsung/s2mpg11.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/platform_device.h>
#include <linux/regmap.h>
#include <linux/wait.h>

static DECLARE_WAIT_QUEUE_HEAD(session_wait);
static bool session_ready, session_done;
module_param(session_ready, bool, 0400);
static int finish_session(const char *value, const struct kernel_param *parameter)
{
	bool finish;
	int ret = kstrtobool(value, &finish);

	if (ret || !finish || startup || !READ_ONCE(session_ready))
		return ret ? ret : -EINVAL;
	WRITE_ONCE(session_done, true);
	wake_up_interruptible(&session_wait);
	return 0;
}
static const struct kernel_param_ops session_ops = {
	.set = finish_session, .get = param_get_bool,
};
module_param_cb(session_done, &session_ops, &session_done, 0600);
MODULE_PARM_DESC(session_done, "Finish the bounded V4L2 camera session");
static bool enable, identify;
static unsigned int sensor_index;
module_param_named(sensor, sensor_index, uint, 0400);
MODULE_PARM_DESC(sensor, "Sensor: 0=IMX355, 1=IMX386, 2=IMX363");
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
		GPIO_LOOKUP("gpp2", 2, "reset", GPIO_ACTIVE_HIGH),
		GPIO_LOOKUP("gpp4", 2, "reset-front", GPIO_ACTIVE_HIGH),
		GPIO_LOOKUP("gpp2", 2, "reset-main", GPIO_ACTIVE_HIGH),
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


struct camera_config {
    const char *name, *paths[4], *pins[3], *function, *reset_chip;
    unsigned int reset_pin, clock_id, address, chip_id;
    const unsigned char *overlay, *stream_overlay;
    size_t overlay_size, stream_size;
    unsigned int avdd_uV;
    u8 held_masks[2];
    u8 masks[5];
    unsigned int num_masks;
};

#define CAMERA_PATHS(usi, controller) \
    { "/soc@0/usi@" usi, "/soc@0/usi@" usi "/i2c@" controller, \
      "/soc@0/usi@" usi "/serial@" controller, "/soc@0/usi@" usi "/spi@" controller }

static const struct camera_config cameras[] = {
    {
        .name = "IMX355", .paths = CAMERA_PATHS("109100c0", "10910000"),
        .pins = { "gpp5-0", "gpp4-0", "gpp4-1" },
        .function = "sensor-mclk2-fn-pins", .reset_chip = "gpp4", .reset_pin = 2,
        .clock_id = CLK_GOUT_CMU_CIS_CLK1, .address = 0x1a, .chip_id = 0x0355,
        .overlay = front_fdt, .overlay_size = sizeof(front_fdt),
        .stream_overlay = front_stream_fdt, .stream_size = sizeof(front_stream_fdt),
        .avdd_uV = 3050000, .held_masks = { BIT(1), BIT(4) },
        .masks = { 2, 0x12 }, .num_masks = 2,
    },
    {
        .name = "IMX386", .paths = CAMERA_PATHS("109200c0", "10920000"),
        .pins = { "gpp3-0", "gpp6-0", "gpp6-1" },
        .function = "sensor-mclk1-fn-pins", .reset_chip = "gpp6", .reset_pin = 3,
        .clock_id = CLK_GOUT_CMU_CIS_CLK0, .address = 0x1a, .chip_id = 0x0386,
        .overlay = rear386_fdt, .overlay_size = sizeof(rear386_fdt),
        .stream_overlay = rear386_stream_fdt, .stream_size = sizeof(rear386_stream_fdt),
        .avdd_uV = 3050000, .held_masks = { BIT(0), BIT(5) },
        .masks = { 1, 0x21 }, .num_masks = 2,
    },
    {
        .name = "IMX363", .paths = CAMERA_PATHS("109000c0", "10900000"),
        .pins = { "gpp9-0", "gpp2-0", "gpp2-1" },
        .function = "sensor-mclk4-fn-pins", .reset_chip = "gpp2", .reset_pin = 2,
        .clock_id = CLK_GOUT_CMU_CIS_CLK3, .address = 0x10, .chip_id = 0x0363,
        .overlay = rear363_fdt, .overlay_size = sizeof(rear363_fdt),
        .stream_overlay = rear363_stream_fdt, .stream_size = sizeof(rear363_stream_fdt),
        .avdd_uV = 2850000, .held_masks = { BIT(2), BIT(5) },
        .masks = { 4, 0x44, 0x45, 0x4d, 0x6d }, .num_masks = 5,
    },
};

/* Write only a checked output enable state from the selected sequence. */
static int write_matrix(struct i2c_client *client, const struct camera_config *cfg, u8 value)
{
    u8 data[] = { 0x11, 0x0d, value }, check;
    unsigned int index;
    int ret;

    if (value) {
        for (index = 0; index < cfg->num_masks; index++)
            if (value == cfg->masks[index])
                break;
        if (index == cfg->num_masks)
            return -EINVAL;
    }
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
        "10840000.pinctrl", "gpp9-0",
        "sensor-mclk4-fn-pins"),
    PIN_MAP_CONFIGS_PIN("pixel6a-camera-pmic", "camera-clock-on",
        "10840000.pinctrl", "gpp9-0", mclk_on),
    PIN_MAP_CONFIGS_PIN("pixel6a-camera-pmic", "camera-clock-off",
        "10840000.pinctrl", "gpp9-0", restore_mclk),
    PIN_MAP_CONFIGS_PIN("pixel6a-camera-pmic", "camera-clock-off",
        "10840000.pinctrl", "gpp2-0", restore_scl),
    PIN_MAP_CONFIGS_PIN("pixel6a-camera-pmic", "camera-clock-off",
        "10840000.pinctrl", "gpp2-1", restore_sda),
};

#include "native-supply.h"

/* Keep ownership until the checked startup detach finishes. */
static struct {
    int (*test)(unsigned int);
    int overlay;
    bool notifier_changed, driver_registered;
} startup_capture;
static struct {
    struct pinctrl *control;
    struct pinctrl_state *off;
    struct regulator *io;
    struct i2c_adapter *adapter;
    struct clk *clock;
    int overlay, direction, value, io_before;
    bool maps_added, pins_changed, reset_changed;
} startup_sensor;
static struct {
    struct gpio_desc *lines[3];
    struct device *gpio_device;
    struct sec_pmic_dev *pmic;
    struct i2c_adapter *adapter;
    struct i2c_client *client;
    struct platform_device *device;
    unsigned int output_before, direction_before;
} startup_owner;

struct held_supply { struct i2c_client *pmic; u8 mask; unsigned int index, sensor; };
static int held_enabled(struct regulator_dev *rdev)
{
	struct held_supply *supply = rdev_get_drvdata(rdev);
	u8 matrix;
	int ret;
	if (native_mode())
		return READ_ONCE(native_owner) == supply->sensor &&
            !!(READ_ONCE(native_requested) & BIT(supply->index));
	ret = read_byte(supply->pmic, 0x110d, &matrix);
	return ret ? ret : !!(matrix & supply->mask);
}
static const struct regulator_ops held_ops = {
	.is_enabled = held_enabled,
	.list_voltage = regulator_list_voltage_linear,
};

static int native_enable(struct regulator_dev *rdev)
{
    struct held_supply *supply = rdev_get_drvdata(rdev);
    return native_request(supply->sensor, supply->index, true);
}
static int native_disable(struct regulator_dev *rdev)
{
    struct held_supply *supply = rdev_get_drvdata(rdev);
    return native_request(supply->sensor, supply->index, false);
}
static const struct regulator_ops native_ops = {
    .enable = native_enable, .disable = native_disable,
    .is_enabled = held_enabled, .list_voltage = regulator_list_voltage_linear,
};

static struct i2c_client *held_pmic;
static unsigned int held_ready;
static const struct regulator_desc held_desc[2] = {
	{ .name = "pixel6a-camera-held-avdd", .ops = &held_ops,
	  .type = REGULATOR_VOLTAGE, .owner = THIS_MODULE,
	  .n_voltages = 1, .min_uV = 3050000 },
	{ .name = "pixel6a-camera-held-dvdd", .ops = &held_ops,
	  .type = REGULATOR_VOLTAGE, .owner = THIS_MODULE,
	  .n_voltages = 1, .min_uV = 1100000 },
};
static int held_probe(struct platform_device *pdev)
{
	struct held_supply *supply;
	struct regulator_desc *desc;
	struct regulator_config cfg = { .dev = &pdev->dev, .of_node = pdev->dev.of_node };
	struct regulator_dev *rdev;
	const char *name;
	unsigned int index, selected = sensor_index;
	int ret;

	if (!held_pmic)
		return -ENODEV;
	ret = of_property_read_string(pdev->dev.of_node, "regulator-name", &name);
	if (ret)
		return ret;
	if (automatic_all) {
		ret = of_property_read_u32(pdev->dev.of_node, "google,sensor-index", &selected);
		if (ret || (selected != 0 && selected != 2))
			return -EINVAL;
		ret = of_property_read_u32(pdev->dev.of_node, "google,supply-index", &index);
		if (ret || index > 1 || strcmp(name, selected == 0 ?
		    (index ? "pixel6a-front-dvdd" : "pixel6a-front-avdd") :
		    (index ? "pixel6a-main-dvdd" : "pixel6a-main-avdd")))
			return -EINVAL;
	} else {
		for (index = 0; index < 2; index++)
			if (!strcmp(name, held_desc[index].name)) break;
	}
	if (index == 2)
		return -EINVAL;
	supply = devm_kzalloc(&pdev->dev, sizeof(*supply), GFP_KERNEL);
	if (!supply)
		return -ENOMEM;
	desc = devm_kmemdup(&pdev->dev, &held_desc[index], sizeof(*desc), GFP_KERNEL);
	if (!desc)
		return -ENOMEM;
	if (!index)
		desc->min_uV = cameras[selected].avdd_uV;
	desc->name = name;
	if (native_mode()) {
        desc->ops = &native_ops;
        desc->supply_name = "vin";
    }
    supply->index = index;
    supply->sensor = selected;
    supply->pmic = held_pmic;
	supply->mask = cameras[selected].held_masks[index];
	cfg.driver_data = supply;
	cfg.init_data = of_get_regulator_init_data(&pdev->dev, cfg.of_node, desc);
	rdev = devm_regulator_register(&pdev->dev, desc, &cfg);
	if (IS_ERR(rdev))
		return PTR_ERR(rdev);
	held_ready++;
	return 0;
}
static const struct of_device_id held_match[] = {
	{ .compatible = "google,pixel6a-camera-held-supply" }, { }
};
static struct platform_driver held_driver = {
	.probe = held_probe,
	.driver = { .name = "pixel6a-camera-held-supply", .of_match_table = held_match }
};

#include "native-graph.h"

/* Register the checked graph before capture. Remove it before power cleanup. */
static int capture_pattern(struct i2c_client *pmic, struct i2c_adapter *adapter,
                           struct regulator *bootstrap_io, bool *bootstrap_enabled)
{
	const struct camera_config *cfg = &cameras[sensor_index];
	char sensor_path[96];
	struct device_node *node;
	struct i2c_client *client;
	int (*test)(unsigned int), ret, cleanup, overlay = 0;
	unsigned int index;
	bool notifier_changed = false, driver_registered = false;

    if (startup_detaching) {
        test = startup_capture.test;
        overlay = startup_capture.overlay;
        notifier_changed = startup_capture.notifier_changed;
        driver_registered = startup_capture.driver_registered;
        ret = test(8);
        goto out;
    }
	if (!cfg->stream_overlay || pattern_test > 5)
		return -EINVAL;
	test = symbol_get(pixel6a_csis_pattern_test);
	if (!test)
		return -ENODEV;
	held_pmic = pmic;
	held_ready = 0;
	ret = platform_driver_register(&held_driver);
	if (ret)
		goto out;
	driver_registered = true;
	ret = of_overlay_fdt_apply(automatic_front ? front_auto_stream_fdt : automatic_main ? rear363_auto_stream_fdt : cfg->stream_overlay,
                              automatic_front ? sizeof(front_auto_stream_fdt) : automatic_main ? sizeof(rear363_auto_stream_fdt) : cfg->stream_size, &overlay, NULL);
	if (ret)
		goto out;
	if (held_ready != 2) {
		ret = -ENODEV;
		goto out;
	}
	snprintf(sensor_path, sizeof(sensor_path), "%s/camera@%x", cfg->paths[1], cfg->address);
	node = of_find_node_by_path(sensor_path);
	if (!node) {
		ret = -ENODEV;
		goto out;
	}
	client = of_find_i2c_device_by_node(node);
	if (!client) {
		struct i2c_board_info info = { .addr = cfg->address, .fwnode = of_fwnode_handle(node) };
		strscpy(info.type, sensor_index == 2 ? "imx363" : sensor_index ? "imx386" : "imx355", sizeof(info.type));
		client = i2c_new_client_device(adapter, &info);
		if (IS_ERR(client)) {
			ret = PTR_ERR(client);
			of_node_put(node);
			goto out;
		}
		get_device(&client->dev);
	}
	of_node_put(node);
	dev_info(&client->dev, "%s native client: driver=%s\n", cfg->name,
			 client->dev.driver ? client->dev.driver->name : "none");
	ret = native_mode() && (!client->dev.driver ||
        strcmp(client->dev.driver->name, automatic_main ? "imx363" : "imx355")) ? -ENODEV : 0;
    put_device(&client->dev);
    if (ret)
        goto out;
    notifier_changed = true;
	ret = test(0);
	if (ret)
		goto out;
	for (index = 0; index < 100; index++) {
		ret = test(pattern_test >= 4 ? pattern_test + 1 : pattern_test == 3 ? 4 : pattern_test);
		if (ret != -EAGAIN)
			break;
		msleep(20);
	}
	if (!ret && pattern_test >= 4) {
		long left;

        if (bootstrap_enabled && *bootstrap_enabled) {
            ret = regulator_disable(bootstrap_io);
            if (ret)
                goto out;
            *bootstrap_enabled = false;
        }

        if (startup) {
            startup_capture.test = test;
            startup_capture.overlay = overlay;
            startup_capture.notifier_changed = notifier_changed;
            startup_capture.driver_registered = driver_registered;
            WRITE_ONCE(session_ready, true);
            return 0;
        }

		WRITE_ONCE(session_ready, true);
		left = wait_event_interruptible_timeout(session_wait,
					READ_ONCE(session_done), (native_mode() ? 180 : 30) * HZ);
		WRITE_ONCE(session_ready, false);
		ret = left < 0 ? left : left ? 0 : -ETIMEDOUT;
		cleanup = test(7);
		if (!ret)
			ret = cleanup;
	}
out:
	WRITE_ONCE(session_ready, false);
	if (notifier_changed) {
		cleanup = test(3);
		if (cleanup && !ret)
			ret = cleanup;
	}
	snprintf(sensor_path, sizeof(sensor_path), "%s/camera@%x", cfg->paths[1], cfg->address);
	node = of_find_node_by_path(sensor_path);
	if (node) {
		client = of_find_i2c_device_by_node(node);
		of_node_put(node);
		if (client) {
			i2c_unregister_device(client);
			put_device(&client->dev);
		}
	}
	if (driver_registered)
        platform_driver_unregister(&held_driver);
    if (native_mode()) {
        cleanup = native_finish();
        if (cleanup && !ret)
            ret = cleanup;
    }
	held_pmic = NULL;
	if (overlay) {
		cleanup = of_overlay_remove(&overlay);
		if (cleanup && !ret)
			ret = cleanup;
	}
	symbol_put(pixel6a_csis_pattern_test);
	pr_info("pixel6a-camera: %s native pattern result=%d\n", cfg->name, ret);
	return ret;
}


static int identify_sensor(struct i2c_client *pmic, struct device *dev)
{
	const struct camera_config *cfg = &cameras[sensor_index];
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
	u8 address[] = { 0, 0x16 }, data[2];
	unsigned int index, powered_steps = 0;
	bool matrix_uncertain = false;
	const u8 expected_vsel[] = { 130, 130, 165, 60, 140, 140, 60 };
	const u16 ldo_base[] = { 0x2000, 0x2200, 0x2300, 0x2500, 0x2700, 0x2900, 0x3100 };
	u8 status, matrix_after;

    if (startup_detaching) {
        control = startup_sensor.control;
        off = startup_sensor.off;
        io = startup_sensor.io;
        adapter = startup_sensor.adapter;
        clock = startup_sensor.clock;
        overlay_id = startup_sensor.overlay;
        direction = startup_sensor.direction;
        value = startup_sensor.value;
        io_before = startup_sensor.io_before;
        maps_added = startup_sensor.maps_added;
        pins_changed = startup_sensor.pins_changed;
        reset_changed = startup_sensor.reset_changed;
        ret = capture_pattern(pmic, adapter, NULL, NULL);
        goto cleanup;
    }
	if (!valid_restore(restore_mclk, restore_mclk_count) ||
	    !valid_restore(restore_scl, restore_scl_count) ||
	    !valid_restore(restore_sda, restore_sda_count))
		return -EINVAL;
	/* Check the factory settings for each selected output. */
	for (index = 0; index < ARRAY_SIZE(expected_vsel); index++) {
		if (!(cfg->masks[cfg->num_masks - 1] & BIT(index)))
			continue;
		if (vsel[index] != expected_vsel[index] ||
		    (index < 2 && range12[index] != 1) ||
		    ((index == 4 || index == 5) && bypass56[index - 4]))
			return -EINVAL;
	}
	mclk_maps[0].data.mux.group = cfg->pins[0];
	mclk_maps[0].data.mux.function = cfg->function;
	mclk_maps[1].data.configs.group_or_pin = cfg->pins[0];
	mclk_maps[2].data.configs.group_or_pin = cfg->pins[0];
	mclk_maps[3].data.configs.group_or_pin = cfg->pins[1];
	mclk_maps[4].data.configs.group_or_pin = cfg->pins[2];
	for (index = 0; index < ARRAY_SIZE(cfg->paths); index++) {
		node = of_find_node_by_path(cfg->paths[index]);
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
	args.args[0] = cfg->clock_id;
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
    if (native_mode()) {
        gpiod_put(reset);
        reset = NULL;
        pins_changed = true;
        ret = pinctrl_select_state(control, active);
        if (ret)
            goto cleanup;
        /* Keep I2C pull-ups on while the controller and sensor register. */
        ret = regulator_enable(io);
        if (ret)
            goto cleanup;
        io_enabled = true;
        goto enable_controller;
    }
    ret = regulator_enable(io);
	if (ret)
		goto cleanup;
	io_enabled = true;
	usleep_range(1000, 2000);
	for (index = 0; index < cfg->num_masks; index++) {
		matrix_uncertain = true;
		ret = write_matrix(pmic, cfg, cfg->masks[index]);
		if (ret)
			goto cleanup;
		matrix_uncertain = false;
		powered_steps++;
		usleep_range(1000, 2000);
	}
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
	for (index = 0; index < ARRAY_SIZE(ldo_base); index++) {
		if (!(cfg->masks[cfg->num_masks - 1] & BIT(index)))
			continue;
		ret = read_byte(pmic, ldo_base[index] + 0xc1, &status);
		if (ret)
			goto cleanup;
		pr_info("pixel6a-camera: %s LDO%u status=0x%02x\n", cfg->name, index + 1, status);
		if (!(status & BIT(1))) {
			ret = -EIO;
			goto cleanup;
		}
	}
	enable_controller:
    ret = of_overlay_fdt_apply(cfg->overlay, cfg->overlay_size, &overlay_id, NULL);
	if (ret)
		goto cleanup;
	node = of_find_node_by_path(cfg->paths[1]);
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
	if (native_mode()) {
        ret = capture_pattern(pmic, adapter, io, &io_enabled);
        if (!ret) {
            sensor_id = cfg->chip_id;
            if (startup) {
                startup_sensor.control = control;
                startup_sensor.off = off;
                startup_sensor.io = io;
                startup_sensor.adapter = adapter;
                startup_sensor.clock = clock;
                startup_sensor.overlay = overlay_id;
                startup_sensor.direction = direction;
                startup_sensor.value = value;
                startup_sensor.io_before = io_before;
                startup_sensor.maps_added = maps_added;
                startup_sensor.pins_changed = pins_changed;
                startup_sensor.reset_changed = reset_changed;
                return 0;
            }
        }
        goto cleanup;
    }
    sensor = i2c_new_dummy_device(adapter, cfg->address);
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
			ret = sensor_id == cfg->chip_id ? 0 : -ENODEV;
		} else {
			ret = ret < 0 ? ret : -EIO;
		}
	}
	if (!ret && pattern_test) {
		i2c_unregister_device(sensor);
		sensor = NULL;
		ret = capture_pattern(pmic, adapter, NULL, NULL);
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
	if (native_mode() && reset_changed && !reset) {
		reset = gpiod_get(dev, "reset", GPIOD_ASIS);
		if (IS_ERR(reset)) {
			if (!ret)
				ret = PTR_ERR(reset);
			reset = NULL;
		}
		if (regulator_is_enabled(io) != io_before && !ret)
			ret = -EIO;
	}
	if (reset_changed && reset)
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
	if (io_enabled && !native_mode()) {
		while (powered_steps && !matrix_uncertain) {
			powered_steps--;
			error = write_matrix(pmic, cfg, powered_steps ? cfg->masks[powered_steps - 1] : 0);
			if (error && !ret)
				ret = error;
			usleep_range(1000, 2000);
		}
		if (matrix_uncertain) {
			error = write_matrix(pmic, cfg, 0);
			if (error && !ret)
				ret = error;
			usleep_range(1000, 2000);
		}
		error = read_byte(pmic, 0x110d, &matrix_after);
		if (error || matrix_after) {
			if (!ret)
				ret = error ? error : -EIO;
		}
		error = regulator_disable(io);
		if (error && !ret)
			ret = error;
		if (regulator_is_enabled(io) != io_before)
			ret = ret ? ret : -EIO;
	}
    if (io_enabled && native_mode()) {
        error = regulator_disable(io);
        if (error && !ret)
            ret = error;
        if (regulator_is_enabled(io) != io_before && !ret)
            ret = -EIO;
    }
	if (reset_changed) {
		if (reset) {
			error = direction ? gpiod_direction_input(reset) : gpiod_direction_output(reset, value);
			if (error && !ret)
				ret = error;
		}
	}
	if (clock)
		clk_put(clock);
	if (io)
		regulator_put(io);
	gpiod_put(reset);
	pr_info("pixel6a-camera: %s sensor ID=0x%04x result=%d\n", cfg->name, sensor_id, ret);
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

static int camera_pmic_run(void)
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

    if (startup_detaching) {
        memcpy(lines, startup_owner.lines, sizeof(lines));
        gpio_device = startup_owner.gpio_device;
        pmic = startup_owner.pmic;
        adapter = startup_owner.adapter;
        client = startup_owner.client;
        device = startup_owner.device;
        output_before = startup_owner.output_before;
        direction_before = startup_owner.direction_before;
        powered = true;
        ret = automatic_all ? native_graph_stop(client, &device->dev) :
              identify_sensor(client, &device->dev);
        if (ret && automatic_all)
            return ret;
        goto power_off;
    }
	if (!enable || sensor_index >= ARRAY_SIZE(cameras) ||
	    pattern_test > 5 || (pattern_test && !identify) ||
        (automatic_front && (sensor_index || pattern_test != 4 || !identify)) ||
        (automatic_main && (sensor_index != 2 || pattern_test != 4 || !identify)) ||
        ((automatic_front + automatic_main + automatic_all) > 1) ||
        (automatic_all && (sensor_index || !startup || pattern_test != 4 || !identify)) ||
        (startup && !native_mode()) ||
	    (sensor_index == 2 && (pattern_test == 1 || pattern_test == 2 || pattern_test == 5)) ||
	    (sensor_index != 2 && pattern_test == 3) ||
	    !of_machine_is_compatible("google,gs101-bluejay"))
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
	pins.table[3].key = cameras[sensor_index].reset_chip;
	pins.table[3].chip_hwnum = cameras[sensor_index].reset_pin;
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
if (native_mode()) {
        native_pmic = client;
        memcpy(native_lines, lines, sizeof(native_lines));
        native_gpio_count = 3;
        ret = native_gpio_off();
        if (ret)
            goto power_off;
    }
    if (identify)
        ret = automatic_all ? native_graph_start(client, &device->dev) :
              identify_sensor(client, &device->dev);
    if (startup && (!ret || (automatic_all && native_fault))) {
        memcpy(startup_owner.lines, lines, sizeof(lines));
        startup_owner.gpio_device = gpio_device;
        startup_owner.pmic = pmic;
        startup_owner.adapter = adapter;
        startup_owner.client = client;
        startup_owner.device = device;
        startup_owner.output_before = output_before;
        startup_owner.direction_before = direction_before;
        __module_get(THIS_MODULE);
        WRITE_ONCE(startup_active, true);
        return 0;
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

static int detach_startup(const char *value, const struct kernel_param *parameter)
{
    bool finish;
    int ret = kstrtobool(value, &finish);

    if (ret || !finish)
        return ret ? ret : -EINVAL;
    mutex_lock(&startup_lock);
    if (!startup_active || startup_detaching) {
        ret = -EINVAL;
        goto out;
    }
    startup_detaching = true;
    ret = camera_pmic_run();
    if (!ret) {
        WRITE_ONCE(startup_active, false);
        module_put(THIS_MODULE);
    }
out:
    mutex_unlock(&startup_lock);
    return ret;
}
static const struct kernel_param_ops startup_detach_ops = {
    .set = detach_startup, .get = param_get_bool,
};
module_param_cb(detach, &startup_detach_ops, &startup_detaching, 0600);
MODULE_PARM_DESC(detach, "Remove the startup camera and restore its saved state");
static int __init camera_pmic_init(void)
{
    return camera_pmic_run();
}
static void __exit camera_pmic_exit(void) { }
module_init(camera_pmic_init);
module_exit(camera_pmic_exit);
MODULE_DESCRIPTION("Pixel 6a camera PMIC power and read checks");
MODULE_LICENSE("GPL");
