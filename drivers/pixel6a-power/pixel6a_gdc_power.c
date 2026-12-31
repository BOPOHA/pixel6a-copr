// SPDX-License-Identifier: GPL-2.0-only
#define DOMAIN_NAME "gdc"
#define DOMAIN_CONFIG 0x2780
#define DOMAIN_STATUS 0x2784
#define DOMAIN_SECURE 0x1ba10204
#define DOMAIN_SAVE_HEADER "gdc-save.h"
#define DOMAIN_FDT gdc_fdt
#define DOMAIN_CLOCKS { .id = "gdc0" }, { .id = "gdc1" }, { .id = "scsc" }
#define DOMAIN_NATIVE_MATCHES "samsung,exynos-gdc"
#include <linux/compiler.h>
#include "gdc-fdt.h"
#include "power-domain.h"
