// SPDX-License-Identifier: GPL-2.0-only
/* Keep the GPU test node until a cold RAM reboot. */
#include <linux/module.h>
#include <linux/of.h>
#include "gpu-fdt.h"

static bool enable;
module_param(enable, bool, 0400);
static int overlay_id;

static int __init pixel6a_gpu_node_init(void)
{
    if (!enable || !of_machine_is_compatible("google,gs101-bluejay"))
        return -ENODEV;
    return of_overlay_fdt_apply(gpu_fdt, sizeof(gpu_fdt), &overlay_id, NULL);
}

module_init(pixel6a_gpu_node_init);
MODULE_DESCRIPTION("Fixed-frequency Bluejay GPU node with cold RAM recovery");
MODULE_LICENSE("GPL");
