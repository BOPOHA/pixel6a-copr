// SPDX-License-Identifier: GPL-2.0-only
#define DOMAIN_NAME "bo"
#define DOMAIN_CONFIG 0x2880
#define DOMAIN_STATUS 0x2884
#define DOMAIN_SECURE 0x1ca10204
#define DOMAIN_SAVE_HEADER "bo-save.h"
#define DOMAIN_FDT bo_fdt
#define DOMAIN_CLOCKS { .id = "bus" }
#define DOMAIN_NATIVE_MATCHES "samsung,exynos-bo", "google,gs101-bo"
#include <linux/compiler.h>
#include "bo-fdt.h"
#include "power-domain.h"
