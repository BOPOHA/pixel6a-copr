// SPDX-License-Identifier: GPL-2.0-only
/* Use the complete public GS101 PMUCAL BO save order. */
static const struct saved_register registers[] = {
    { 0, 0x1800, 0xffffffff },
    { 0, 0x0600, 0xffffffff },
    { 0, 0x3034, 0xffffffff },
    { 0, 0x3030, 0xffffffff },
    { 0, 0x302c, 0xffffffff },
    { 0, 0x3028, 0xffffffff },
    { 0, 0x3024, 0xffffffff },
    { 0, 0x3020, 0xffffffff },
    { 0, 0x301c, 0xffffffff },
    { 0, 0x3018, 0xffffffff },
    { 0, 0x3014, 0xffffffff },
    { 0, 0x3010, 0xffffffff },
    { 0, 0x300c, 0xffffffff },
    { 0, 0x3000, 0xffffffff },
    { 0, 0x0800, 0xffffffff },
    { 1, 0x0104, 0xffffffff },
    { 1, 0x0108, 0xffffffff },
};
