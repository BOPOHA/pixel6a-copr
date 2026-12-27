// SPDX-License-Identifier: GPL-2.0-only
/* Add the SPI boot client without modem power or PCIe control. */
#define MODEM_REQUIRE_HSI1 0
#define MODEM_OVERLAY_FILE "pixel6a/modem-spi.dtbo"
#include "pixel6a_modem_node.h"
