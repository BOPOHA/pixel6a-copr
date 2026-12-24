// SPDX-License-Identifier: GPL-2.0-only
#include <linux/module.h>
#include <linux/of.h>
#include "gsa-fdt.h"

static bool enable;
module_param(enable, bool, 0400);
static int overlay_id;

static int __init pixel6a_node_init(void)
{
    struct device_node *node;

    if (!enable || !of_machine_is_compatible("google,gs101-bluejay"))
        return -ENODEV;
    node = of_find_node_by_path("/pixel6a-gsa-test");
    if (node) {
        of_node_put(node);
        return -EBUSY;
    }
    return of_overlay_fdt_apply(gsa_fdt, sizeof(gsa_fdt), &overlay_id, NULL);
}

/* Keep the overlay until restart. Do not remove active hardware nodes. */
module_init(pixel6a_node_init);
MODULE_DESCRIPTION("Bluejay gsa nodes for the exact kernel RPM");
MODULE_LICENSE("GPL");
