#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Test SPI transfer selection with and without polling."""
from pathlib import Path
import subprocess
import sys
import tempfile

source = (Path(sys.argv[1]) / 'drivers/spi/spi-s3c64xx.c').read_text()
assert 'sci->polling = !of_property_present(dev->of_node, "dmas");' in source
start = source.index('\tif (!is_polling(sdd) && xfer->len >= fifo_len &&')
end = source.index('\n\t\tif (use_irq) {', start)
selection = source[start:end]
program = r'''
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
#define S3C64XX_SPI_POLLING_SIZE 32
#define is_polling(x) ((x)->cntrlr_info->polling)
struct spi_transfer { unsigned int len; const void *tx_buf; void *rx_buf; };
struct controller_info { bool polling; };
struct sdd {
    struct controller_info *cntrlr_info;
    struct { void *ch; } rx_dma, tx_dma;
};
static unsigned int select_transfer(struct sdd *sdd, struct spi_transfer *xfer)
{
    const unsigned int fifo_len = 64;
    bool use_dma = false, use_irq = false;
    const void *tx_buf = NULL;
    void *rx_buf = NULL;
    unsigned int origin_len = 0, target_len = 0;
''' + selection + r'''
        (void)tx_buf; (void)rx_buf; (void)origin_len; (void)target_len;
        return (use_dma ? 2 : 0) | (use_irq ? 1 : 0);
    } while (0);
}
int main(void)
{
    const unsigned int lengths[] = { 1, 16, 32, 33, 35, 63, 64, 65 };
    struct sdd sdd = { 0 };
    struct controller_info settings;
    unsigned int cases = 0;
    sdd.cntrlr_info = &settings;
    for (unsigned int polling = 0; polling < 2; polling++)
    for (unsigned int rx = 0; rx < 2; rx++)
    for (unsigned int tx = 0; tx < 2; tx++)
    for (unsigned int i = 0; i < sizeof(lengths) / sizeof(lengths[0]); i++) {
        settings.polling = polling;
        sdd.rx_dma.ch = rx ? &sdd : NULL;
        sdd.tx_dma.ch = tx ? &sdd : NULL;
        struct spi_transfer xfer = { .len = lengths[i] };
        unsigned int selected = select_transfer(&sdd, &xfer);
        if (polling)
            assert(selected == 0);
        else if (rx && tx && lengths[i] >= 64)
            assert(selected == 2);
        else
            assert(selected == (lengths[i] > 32 ? 1U : 0U));
        cases++;
    }
    printf("%u SPI polling, interrupt, DMA, and FIFO cases passed.\n", cases);
    return 0;
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-spi-polling-') as work:
    binary = str(Path(work) / 'spi-check')
    subprocess.run(['clang', '-std=c11', '-Wall', '-Wextra', '-Werror',
                    '-x', 'c', '-', '-o', binary], input=program,
                   text=True, check=True)
    subprocess.run([binary], check=True)
