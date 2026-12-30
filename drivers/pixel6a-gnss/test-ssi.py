#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test the receive function with simulated SSI replies."""
from pathlib import Path
import subprocess
import tempfile

source=Path(__file__).with_name('pixel6a_gnss.c').read_text()
start=source.index('static int read_frame(')
end=source.index('/* Preserve BBD frame state',start)
prefix=r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <stdio.h>
typedef uint8_t u8;
#define BIT(n) (1U << (n))
#define GFP_KERNEL 0
#define min(a,b) ((a)<(b)?(a):(b))
#define min_t(t,a,b) min((t)(a),(t)(b))
struct spi_device { int unused; };
struct spi_transfer { unsigned int len, bits_per_word, speed_hz; void *tx_buf, *rx_buf; };
static bool transport;
static unsigned int status, announced, received, payload[32];
static u8 replies[2][35];
static unsigned int phase;
static int fail_phase;
static void *kzalloc(size_t size, int flags) { (void)flags; return calloc(1,size); }
#define kfree free
static int spi_sync_transfer(struct spi_device *spi,struct spi_transfer *t,unsigned int count) {
    (void)spi;
    assert(count==1 && phase<2 && t->len<=35 && t->len>=3);
    assert(((u8 *)t->tx_buf)[0]==0x70);
    if ((int)phase==fail_phase) return -EIO;
    memcpy(t->rx_buf,replies[phase++],t->len);
    return 0;
}
static void setup(unsigned int first,unsigned int second) {
    memset(replies,0,sizeof(replies));
    memset(payload,0,sizeof(payload));
    replies[0][1]=first & 255; replies[0][2]=first >> 8;
    replies[1][1]=second & 255; replies[1][2]=second >> 8;
    phase=0;fail_phase=-1;transport=false;received=0;
}
'''
suffix=r'''
int main(void) {
    struct spi_device spi={0};
    setup(0,0); assert(read_frame(&spi)==0 && transport && received==0);
    setup(4,4); replies[0][0]=BIT(6); assert(read_frame(&spi)==-EPROTO && !transport);
    setup(8190,0); assert(read_frame(&spi)==-EPROTO && !transport);
    setup(4,8190); assert(read_frame(&spi)==-EPROTO && !transport && received==0);
    setup(4,4); replies[1][0]=BIT(6); assert(read_frame(&spi)==-EPROTO && !transport);
    setup(4,4); fail_phase=0; assert(read_frame(&spi)==-EIO && !transport);
    setup(4,4); fail_phase=1; assert(read_frame(&spi)==-EIO && !transport);
    setup(4,4); replies[1][3]=17; replies[1][6]=34;
    assert(read_frame(&spi)==0 && transport && received==4 && payload[0]==17 && payload[3]==34);
    setup(8189,8189); assert(read_frame(&spi)==0 && transport && received==32);
    puts("Nine SSI receive cases passed.");
    return 0;
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-ssi-') as directory:
    path=Path(directory)
    (path/'test.c').write_text(prefix+source[start:end]+suffix)
    subprocess.run(['clang','-std=c11','-Wall','-Wextra','-Werror','-O2',str(path/'test.c'),'-o',str(path/'test')],check=True)
    subprocess.run([str(path/'test')],check=True)
