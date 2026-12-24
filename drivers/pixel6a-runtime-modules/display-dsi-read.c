// SPDX-License-Identifier: GPL-2.0-only
/* Read the active Bluejay panel through the native DSI host. */
#include <linux/module.h>
#include <linux/of.h>
#include <drm/drm_mipi_dsi.h>
#include <video/mipi_display.h>

static unsigned int power_state;
static unsigned int brightness;
module_param(power_state, uint, 0400);
module_param(brightness, uint, 0400);

static int __init pixel6a_dsi_read_init(void)
{
    struct device_node *node;
    struct mipi_dsi_device *dsi;
    u8 power, level[2];
    int ret;

    if (!of_machine_is_compatible("google,gs101-bluejay"))
        return -ENODEV;
    node = of_find_node_by_path("/soc@0/dsi@1c2c0000/panel@0");
    if (!node)
        return -ENODEV;
    if (!of_device_is_compatible(node, "samsung,s6e3fc3_6a")) {
        of_node_put(node);
        return -ENODEV;
    }
    dsi = of_find_mipi_dsi_device_by_node(node);
    of_node_put(node);
    if (!dsi)
        return -ENODEV;
    ret = mipi_dsi_dcs_get_power_mode(dsi, &power);
    if (ret)
        goto done;
    power_state = power;
    if ((power & 0x1c) != 0x1c) {
        ret = -EIO;
        goto done;
    }
    ret = mipi_dsi_dcs_read(dsi, MIPI_DCS_GET_DISPLAY_BRIGHTNESS, level, sizeof(level));
    if (ret < 0)
        goto done;
    if (ret != sizeof(level)) {
        ret = -EIO;
        goto done;
    }
    brightness = (level[0] << 8) | level[1];
    if (brightness > 2047) {
        ret = -ERANGE;
        goto done;
    }
    pr_info("pixel6a-dsi-read: Power mode %#x, brightness %u. No display state command.\n",
        power_state, brightness);
    ret = 0;
done:
    put_device(&dsi->dev);
    return ret;
}

static void __exit pixel6a_dsi_read_exit(void)
{
}

module_init(pixel6a_dsi_read_init);
module_exit(pixel6a_dsi_read_exit);
MODULE_DESCRIPTION("Read the active Bluejay panel power and brightness");
MODULE_LICENSE("GPL");
