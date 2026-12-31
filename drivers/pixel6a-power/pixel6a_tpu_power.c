// SPDX-License-Identifier: GPL-2.0-only
#define DOMAIN_NAME "tpu"
#define DOMAIN_CONFIG 0x2900
#define DOMAIN_STATUS 0x2904
#define DOMAIN_SECURE 0x1cc10204
#define DOMAIN_SAVE_HEADER "tpu-save.h"
#define DOMAIN_FDT tpu_fdt
#define DOMAIN_CLOCKS { .id = "bus" }, { .id = "tpu" }, { .id = "tpuctl" }, { .id = "uart" }
#define DOMAIN_NATIVE_MATCHES "google,edgetpu-gs101", "google,gs101-tpu"
#include <linux/compiler.h>
#include <linux/iopoll.h>
static int tpu_restore_step(unsigned int index);
#define DOMAIN_RESTORE_STEP(index) tpu_restore_step(index)
#include "tpu-fdt.h"
#include "power-domain.h"

static int tpu_restore_step(unsigned int index)
{
    u32 value;

    /* Check PLL lock before the next saved register is restored. */
    if (index != 11)
        return 0;
    value = readl(regions[0] + 0x010c);
    if (!(value & BIT(31)))
        return 0;
    return readl_poll_timeout(regions[0] + 0x010c, value,
                              value & BIT(29), 50, 20000);
}
