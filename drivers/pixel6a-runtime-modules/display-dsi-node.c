// SPDX-License-Identifier: GPL-2.0-only
/* Keep the test overlay until a cold RAM reboot. */
#include <linux/module.h>
#include <linux/of.h>
#include "display-dsi-fdt.h"

static bool enable;
module_param(enable, bool, 0400);
static int overlay_id;

static int __init pixel6a_dsi_node_init(void)
{
    if (!enable || !of_machine_is_compatible("google,gs101-bluejay"))
        return -ENODEV;
    return of_overlay_fdt_apply(display_dsi_fdt, sizeof(display_dsi_fdt),
        &overlay_id, NULL);
}

module_init(pixel6a_dsi_node_init);
MODULE_DESCRIPTION("Bluejay DSI test nodes with cold RAM recovery");
MODULE_LICENSE("GPL");
