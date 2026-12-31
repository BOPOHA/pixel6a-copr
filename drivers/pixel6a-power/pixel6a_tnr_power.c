// SPDX-License-Identifier: GPL-2.0-only
#define DOMAIN_NAME "tnr"
#define DOMAIN_CONFIG 0x2800
#define DOMAIN_STATUS 0x2804
#define DOMAIN_SECURE 0x1bc10204
#define DOMAIN_SAVE_HEADER "tnr-save.h"
#define DOMAIN_FDT tnr_fdt
#define DOMAIN_CLOCKS { .id = "tnr" }
#define DOMAIN_NATIVE_MATCHES "samsung,exynos-tnr", "google,gs101-tnr"
#include <linux/compiler.h>
#include "tnr-fdt.h"
#include <linux/of_platform.h>
static int tnr_prepare_off(void);
#define DOMAIN_PRE_OFF() tnr_prepare_off()
#include "power-domain.h"

static bool condition_checked, condition_matches;
module_param(condition_checked, bool, 0400);
module_param(condition_matches, bool, 0400);

static int tnr_update_qch(u32 product_id)
{
    const unsigned int offsets[] = { 0x30e4, 0x30e8 };
    unsigned int index;

    condition_matches = product_id == 0x09845000;
    if (!condition_matches)
        return 0;
    for (index = 0; index < ARRAY_SIZE(offsets); index++) {
        void __iomem *address = regions[0] + offsets[index];
        u32 value = readl(address);

        writel((value & ~7U) | 4U, address);
        if ((readl(address) & 7U) != 4U)
            return -EIO;
    }
    return 0;
}

static int tnr_prepare_off(void)
{
    struct device_node *node;
    struct platform_device *pdev;
    struct regmap *map;
    unsigned int product_id;
    int ret;

    /* Read the stock condition through the existing OTP driver. */
    node = of_find_compatible_node(NULL, NULL, "google,gs101-otp");
    if (!node)
        return -ENODEV;
    pdev = of_find_device_by_node(node);
    of_node_put(node);
    if (!pdev)
        return -EPROBE_DEFER;
    if (!pdev->dev.driver) {
        ret = -EPROBE_DEFER;
        goto out;
    }
    map = dev_get_regmap(&pdev->dev, NULL);
    if (!map) {
        ret = -ENODEV;
        goto out;
    }
    ret = regmap_read(map, 0, &product_id);
out:
    put_device(&pdev->dev);
    if (ret)
        return ret;
    condition_checked = true;
    return tnr_update_qch(product_id);
}
