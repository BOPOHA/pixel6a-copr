// SPDX-License-Identifier: GPL-2.0-only
#define DOMAIN_NAME "mcsc"
#define DOMAIN_CONFIG 0x2700
#define DOMAIN_STATUS 0x2704
#define DOMAIN_SECURE 0x1b710204
#define DOMAIN_SAVE_HEADER "mcsc-save.h"
#define DOMAIN_FDT mcsc_fdt
#define DOMAIN_CLOCKS { .id = "itsc" }, { .id = "mcsc" }
#define DOMAIN_NATIVE_MATCHES "samsung,exynos-mcsc", "samsung,exynos5-mcsc", "samsung,exynos-mcs"
#include <linux/compiler.h>
#include "mcsc-fdt.h"
#include "power-domain.h"
