// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/of.h>
#include "bluejay_alsa_fdt.h"

static bool enable;
module_param(enable, bool, 0400);
static int overlay_id;

static int __init pixel6a_alsa_node_init(void)
{
    if (!enable || !of_machine_is_compatible("google,gs101-bluejay"))
        return -ENODEV;
    return of_overlay_fdt_apply(bluejay_alsa_fdt, sizeof(bluejay_alsa_fdt),
                               &overlay_id, NULL);
}

static void __exit pixel6a_alsa_node_exit(void)
{
    WARN_ON(of_overlay_remove(&overlay_id));
}
module_init(pixel6a_alsa_node_init);
module_exit(pixel6a_alsa_node_exit);
MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Bluejay ALSA card overlay");
