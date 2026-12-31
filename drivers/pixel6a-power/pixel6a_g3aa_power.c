// SPDX-License-Identifier: GPL-2.0-only
#define DOMAIN_NAME "g3aa"
#define DOMAIN_CONFIG 0x2580
#define DOMAIN_STATUS 0x2584
#define DOMAIN_SECURE 0x1a810204
#define DOMAIN_SAVE_HEADER "g3aa-save.h"
#define DOMAIN_FDT g3aa_fdt
#define DOMAIN_CLOCKS { .id = "g3aa" }
#define DOMAIN_NATIVE_MATCHES "samsung,exynos-g3aa", "google,gs101-g3aa"
#include <linux/compiler.h>
#include "g3aa-fdt.h"
#include "power-domain.h"
