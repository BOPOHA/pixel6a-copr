/* SPDX-License-Identifier: GPL-2.0-only */
/* Register both sensors before the media graph is published. */
#include "native-stream-fdt.h"
static unsigned long restore_front_mclk[6], restore_front_scl[6], restore_front_sda[6];
static unsigned long restore_main_mclk[6], restore_main_scl[6], restore_main_sda[6];
static int restore_front_mclk_count, restore_front_scl_count, restore_front_sda_count;
static int restore_main_mclk_count, restore_main_scl_count, restore_main_sda_count;
module_param_array(restore_front_mclk, ulong, &restore_front_mclk_count, 0400);
module_param_array(restore_front_scl, ulong, &restore_front_scl_count, 0400);
module_param_array(restore_front_sda, ulong, &restore_front_sda_count, 0400);
module_param_array(restore_main_mclk, ulong, &restore_main_mclk_count, 0400);
module_param_array(restore_main_scl, ulong, &restore_main_scl_count, 0400);
module_param_array(restore_main_sda, ulong, &restore_main_sda_count, 0400);
static unsigned int registered_sensors;
module_param(registered_sensors, uint, 0400);
static struct pinctrl_map native_maps[] = {
    PIN_MAP_MUX_GROUP("pixel6a-camera-pmic", "native-camera-on",
        "10840000.pinctrl", "gpp5-0", "sensor-mclk2-fn-pins"),
    PIN_MAP_CONFIGS_PIN("pixel6a-camera-pmic", "native-camera-on",
        "10840000.pinctrl", "gpp5-0", mclk_on),
    PIN_MAP_MUX_GROUP("pixel6a-camera-pmic", "native-camera-on",
        "10840000.pinctrl", "gpp9-0", "sensor-mclk4-fn-pins"),
    PIN_MAP_CONFIGS_PIN("pixel6a-camera-pmic", "native-camera-on",
        "10840000.pinctrl", "gpp9-0", mclk_on),
    PIN_MAP_CONFIGS_PIN("pixel6a-camera-pmic", "native-camera-off",
        "10840000.pinctrl", "gpp5-0", restore_front_mclk),
    PIN_MAP_CONFIGS_PIN("pixel6a-camera-pmic", "native-camera-off",
        "10840000.pinctrl", "gpp4-0", restore_front_scl),
    PIN_MAP_CONFIGS_PIN("pixel6a-camera-pmic", "native-camera-off",
        "10840000.pinctrl", "gpp4-1", restore_front_sda),
    PIN_MAP_CONFIGS_PIN("pixel6a-camera-pmic", "native-camera-off",
        "10840000.pinctrl", "gpp9-0", restore_main_mclk),
    PIN_MAP_CONFIGS_PIN("pixel6a-camera-pmic", "native-camera-off",
        "10840000.pinctrl", "gpp2-0", restore_main_scl),
    PIN_MAP_CONFIGS_PIN("pixel6a-camera-pmic", "native-camera-off",
        "10840000.pinctrl", "gpp2-1", restore_main_sda),
};
static struct {
    struct pinctrl *control;
    struct pinctrl_state *off;
    struct regulator *io;
    struct i2c_adapter *adapters[2];
    struct i2c_client *clients[2];
    int overlays[2], graph, directions[2], values[2];
    int (*test)(unsigned int);
    bool maps_added, pins_changed, io_enabled, io_checked, driver_registered, notifier_changed;
    bool reset_changed[2];
} native_graph;
static const unsigned int native_indices[] = { 0, 2 };
static const char * const native_resets[] = { "reset-front", "reset-main" };

static int native_graph_stop(struct i2c_client *pmic, struct device *dev)
{
    struct gpio_desc *reset;
    unsigned int index;
    int ret;

    if (native_fault)
        return native_fault;
    if (native_graph.notifier_changed) {
        ret = native_graph.test(8);
        if (ret)
            return ret;
        ret = native_graph.test(3);
        if (ret)
            return ret;
        native_graph.notifier_changed = false;
    }
    for (index = ARRAY_SIZE(native_indices); index-- > 0;) {
        if (native_graph.clients[index]) {
            i2c_unregister_device(native_graph.clients[index]);
            put_device(&native_graph.clients[index]->dev);
            native_graph.clients[index] = NULL;
        }
    }
    if (native_graph.driver_registered) {
        platform_driver_unregister(&held_driver);
        native_graph.driver_registered = false;
    }
    ret = native_finish();
    if (ret)
        return ret;
    if (native_graph.graph) {
        ret = of_overlay_remove(&native_graph.graph);
        if (ret)
            return ret;
    }
    held_pmic = NULL;
    for (index = ARRAY_SIZE(native_indices); index-- > 0;) {
        if (native_graph.adapters[index]) {
            i2c_put_adapter(native_graph.adapters[index]);
            native_graph.adapters[index] = NULL;
        }
        if (native_graph.overlays[index]) {
            ret = of_overlay_remove(&native_graph.overlays[index]);
            if (ret)
                return ret;
        }
        if (native_graph.reset_changed[index]) {
            reset = gpiod_get(dev, native_resets[index], GPIOD_ASIS);
            if (IS_ERR(reset))
                return PTR_ERR(reset);
            ret = native_graph.directions[index] ? gpiod_direction_input(reset) :
                  gpiod_direction_output(reset, native_graph.values[index]);
            gpiod_put(reset);
            if (ret)
                return ret;
            native_graph.reset_changed[index] = false;
        }
    }
    if (native_graph.io_enabled) {
        ret = regulator_disable(native_graph.io);
        if (ret)
            return ret;
        native_graph.io_enabled = false;
    }
    if (native_graph.io) {
        if (native_graph.io_checked) {
            ret = regulator_is_enabled(native_graph.io);
            if (ret)
                return ret < 0 ? ret : -EBUSY;
        }
        regulator_put(native_graph.io);
        native_graph.io = NULL;
    }
    if (native_graph.pins_changed) {
        ret = pinctrl_select_state(native_graph.control, native_graph.off);
        if (ret)
            return ret;
        native_graph.pins_changed = false;
    }
    if (native_graph.control) {
        pinctrl_put(native_graph.control);
        native_graph.control = NULL;
    }
    if (native_graph.maps_added) {
        pinctrl_unregister_mappings(native_maps);
        native_graph.maps_added = false;
    }
    if (native_graph.test) {
        symbol_put(pixel6a_csis_pattern_test);
        native_graph.test = NULL;
    }
    registered_sensors = 0;
    return 0;
}

static int native_graph_start(struct i2c_client *pmic, struct device *dev)
{
    struct pinctrl_state *on;
    struct gpio_desc *reset;
    struct device_node *node;
    struct of_phandle_args args = { .args_count = 1 };
    struct clk *clock;
    unsigned int index, path, attempt;
    int ret, cleanup, stage = 0;
    char sensor_path[96];

    if (!valid_restore(restore_front_mclk, restore_front_mclk_count) ||
        !valid_restore(restore_front_scl, restore_front_scl_count) ||
        !valid_restore(restore_front_sda, restore_front_sda_count) ||
        !valid_restore(restore_main_mclk, restore_main_mclk_count) ||
        !valid_restore(restore_main_scl, restore_main_scl_count) ||
        !valid_restore(restore_main_sda, restore_main_sda_count))
        return -EINVAL;
    for (index = 0; index < ARRAY_SIZE(native_indices); index++) {
        const struct camera_config *cfg = &cameras[native_indices[index]];
        for (path = 0; path < ARRAY_SIZE(cfg->paths); path++) {
            node = of_find_node_by_path(cfg->paths[path]);
            if (!node)
                return -ENODEV;
            ret = of_device_is_available(node) ? -EBUSY : 0;
            of_node_put(node);
            if (ret)
                return ret;
        }
        node = of_find_compatible_node(NULL, NULL, "google,gs101-cmu-top");
        if (!node)
            return -ENODEV;
        args.np = node;
        args.args[0] = cfg->clock_id;
        clock = of_clk_get_from_provider(&args);
        of_node_put(node);
        if (IS_ERR(clock))
            return PTR_ERR(clock);
        ret = clk_get_rate(clock) == 24576000 ? 0 : -EINVAL;
        clk_put(clock);
        if (ret)
            return ret;
    }
    stage = 1;
    native_graph.io = regulator_get_optional(dev, "ldo15s");
    if (IS_ERR(native_graph.io)) {
        ret = PTR_ERR(native_graph.io);
        native_graph.io = NULL;
        return ret;
    }
    if (regulator_is_enabled(native_graph.io) != 0 ||
        regulator_get_voltage(native_graph.io) != 1800000) {
        ret = -EBUSY;
        goto fail;
    }
    native_graph.io_checked = true;
    stage = 2;
    ret = pinctrl_register_mappings(native_maps, ARRAY_SIZE(native_maps));
    if (ret)
        goto fail;
    native_graph.maps_added = true;
    native_graph.control = pinctrl_get(dev);
    if (IS_ERR(native_graph.control)) {
        ret = PTR_ERR(native_graph.control);
        native_graph.control = NULL;
        goto fail;
    }
    stage = 3;
    on = pinctrl_lookup_state(native_graph.control, "native-camera-on");
    native_graph.off = pinctrl_lookup_state(native_graph.control, "native-camera-off");
    if (IS_ERR(on) || IS_ERR(native_graph.off)) {
        ret = -EINVAL;
        goto fail;
    }
    native_graph.pins_changed = true;
    stage = 4;
    ret = pinctrl_select_state(native_graph.control, on);
    if (ret)
        goto fail;
    stage = 5;
    for (index = 0; index < ARRAY_SIZE(native_indices); index++) {
        reset = gpiod_get(dev, native_resets[index], GPIOD_ASIS);
        if (IS_ERR(reset)) {
            ret = PTR_ERR(reset);
            goto fail;
        }
        native_graph.directions[index] = gpiod_get_direction(reset);
        native_graph.values[index] = gpiod_get_value_cansleep(reset);
        if (native_graph.directions[index] < 0 || native_graph.values[index] != 0) {
            gpiod_put(reset);
            ret = -EBUSY;
            goto fail;
        }
        native_graph.reset_changed[index] = true;
        ret = gpiod_direction_output(reset, 0);
        gpiod_put(reset);
        if (ret)
            goto fail;
    }
    stage = 6;
    ret = regulator_enable(native_graph.io);
    if (ret)
        goto fail;
    native_graph.io_enabled = true;
    stage = 7;
    for (index = 0; index < ARRAY_SIZE(native_indices); index++) {
        const struct camera_config *cfg = &cameras[native_indices[index]];
        ret = of_overlay_fdt_apply(cfg->overlay, cfg->overlay_size,
                                  &native_graph.overlays[index], NULL);
        if (ret)
            goto fail;
        node = of_find_node_by_path(cfg->paths[1]);
        if (!node) {
            ret = -ENODEV;
            goto fail;
        }
        for (attempt = 0; attempt < 20; attempt++) {
            native_graph.adapters[index] = of_get_i2c_adapter_by_node(node);
            if (native_graph.adapters[index])
                break;
            msleep(10);
        }
        of_node_put(node);
        if (!native_graph.adapters[index]) {
            ret = -ENODEV;
            goto fail;
        }
    }
    stage = 8;
    native_graph.test = symbol_get(pixel6a_csis_pattern_test);
    if (!native_graph.test) {
        ret = -ENODEV;
        goto fail;
    }
    held_pmic = pmic;
    held_ready = 0;
    stage = 9;
    ret = platform_driver_register(&held_driver);
    if (ret)
        goto fail;
    native_graph.driver_registered = true;
    stage = 10;
    ret = of_overlay_fdt_apply(native_stream_fdt, sizeof(native_stream_fdt),
                              &native_graph.graph, NULL);
    if (ret)
        goto fail;
    if (held_ready != 4) {
        ret = -ENODEV;
        goto fail;
    }
    stage = 11;
    for (index = 0; index < ARRAY_SIZE(native_indices); index++) {
        const struct camera_config *cfg = &cameras[native_indices[index]];
        snprintf(sensor_path, sizeof(sensor_path), "%s/camera@%x", cfg->paths[1], cfg->address);
        node = of_find_node_by_path(sensor_path);
        if (!node) {
            ret = -ENODEV;
            goto fail;
        }
        native_graph.clients[index] = of_find_i2c_device_by_node(node);
        if (!native_graph.clients[index]) {
            struct i2c_board_info info = { .addr = cfg->address, .fwnode = of_fwnode_handle(node) };
            strscpy(info.type, index ? "imx363" : "imx355", sizeof(info.type));
            native_graph.clients[index] = i2c_new_client_device(native_graph.adapters[index], &info);
            if (IS_ERR(native_graph.clients[index])) {
                ret = PTR_ERR(native_graph.clients[index]);
                native_graph.clients[index] = NULL;
                of_node_put(node);
                goto fail;
            }
            get_device(&native_graph.clients[index]->dev);
        }
        of_node_put(node);
        if (!native_graph.clients[index]->dev.driver ||
            strcmp(native_graph.clients[index]->dev.driver->name, index ? "imx363" : "imx355")) {
            ret = -ENODEV;
            goto fail;
        }
        registered_sensors |= BIT(native_indices[index]);
    }
    stage = 12;
    native_graph.notifier_changed = true;
    ret = native_graph.test(0);
    if (ret)
        goto fail;
    for (attempt = 0; attempt < 100; attempt++) {
        ret = native_graph.test(5);
        if (ret != -EAGAIN)
            break;
        msleep(20);
    }
    if (ret)
        goto fail;
    stage = 13;
    ret = regulator_disable(native_graph.io);
    if (ret)
        goto fail;
    native_graph.io_enabled = false;
    return 0;
fail:
    dev_err(dev, "camera graph startup stage %d failed: %d\n", stage, ret);
    cleanup = native_graph_stop(pmic, dev);
    if (cleanup) {
        native_fault = cleanup;
        dev_err(dev, "camera graph cleanup failed: %d\n", cleanup);
    }
    return ret;
}
