#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test bounded GNSS synchronization without hardware access."""
from pathlib import Path
import subprocess
import tempfile

root=Path(__file__).resolve().parent
s=(root/'pixel6a_gnss.c').read_text()
functions=s[s.index('/* Preserve BBD frame state'):s.index('static int __init')]
# This is the public Broadcom synchronization reply for request one.
reply=bytes.fromhex('b000000880010001010000ff0000ff43b001')
reply_c=', '.join(str(x) for x in reply)
prefix=r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <stdio.h>
typedef uint8_t u8;
typedef uint32_t u32;
#define BIT(n) (1U << (n))
#define GFP_KERNEL 0
#define min(a,b) ((a)<(b)?(a):(b))
#define pr_info(...) do { } while (0)
struct spi_device { int unused; };
struct spi_transfer { unsigned int len, bits_per_word, speed_hz; void *tx_buf, *rx_buf; };
static unsigned int status, received, payload[32], tx_bytes, sync_polls;
static bool sync_response, version_response;
static unsigned int next_sequence, next_reliable, asic_version, rom_version, patch_version;
static unsigned int transfers, reads, writes;
static bool transfer_error, ack_on_write;
static u8 response[35];
static void *kzalloc(size_t size,int flags) { (void)flags; return calloc(1,size); }
#define kfree free
static void msleep(unsigned int ms) { assert(ms==10 || ms==100); }
static int spi_sync_transfer(struct spi_device *spi,struct spi_transfer *t,unsigned int n) {
 (void)spi;
 assert(n==1 && t->len>=3 && t->len<=35);
 assert(((u8 *)t->tx_buf)[0]==0x50 && ((u8 *)t->tx_buf)[1]==t->len-3);
 assert(((u8 *)t->tx_buf)[2]==0 && t->bits_per_word==8 && t->speed_hz==1000000);
 transfers++;writes++;
 if(transfer_error)return -EIO;
 memcpy(t->rx_buf,response,t->len);
 return 0;
}
static int read_frame(struct spi_device *spi) {
 (void)spi;reads++;received=0;return 0;
}
static void reset_decoder(void);
static void setup(void) {
 memset(response,0,sizeof(response));memset(payload,0,sizeof(payload));
 status=received=tx_bytes=sync_polls=transfers=reads=writes=0;
 sync_response=version_response=transfer_error=ack_on_write=false;
 reset_decoder();
}
'''
suffix=r'''
static void reset_decoder(void) { memset(&decoder,0,sizeof(decoder)); }
int main(void) {
 const u8 reply[] = {REPLY};
 struct spi_device spi={0};u8 data[32]={0};
 setup();received=sizeof(reply);for(unsigned i=0;i<received;i++)payload[i]=reply[i];
 assert(sync_reply());
 payload[received-3]^=1;sync_response=false;reset_decoder();assert(!sync_reply());
 payload[received-3]^=1;payload[received-1]=2;sync_response=false;reset_decoder();assert(!sync_reply());
 setup();received=32;memset(payload,0xff,sizeof(payload));assert(!sync_reply());
 setup();received=3;payload[0]=0xb0;payload[1]=0;payload[2]=0xb0;assert(!sync_reply());
 setup();assert(write_frame(&spi,data,0)==-EINVAL && transfers==0);
 assert(write_frame(&spi,data,33)==-EINVAL && transfers==0);
 assert(write_frame(&spi,data,32)==0 && tx_bytes==32 && received==0);
 setup();response[0]=BIT(6);assert(write_frame(&spi,data,13)==-EPROTO && tx_bytes==0);
 setup();response[1]=254;response[2]=31;assert(write_frame(&spi,data,13)==-EPROTO && tx_bytes==0);
 setup();transfer_error=true;assert(write_frame(&spi,data,13)==-EIO && tx_bytes==0);
 setup();response[1]=4;response[3]=1;response[6]=2;
 assert(write_frame(&spi,data,13)==0 && received==4 && payload[0]==1 && payload[3]==2);
 setup();assert(synchronize_receiver(&spi)==-ETIMEDOUT);
 assert(tx_bytes==45 && sync_polls==100 && reads==100 && writes==2 && !sync_response);
 setup();transfer_error=true;assert(synchronize_receiver(&spi)==-EIO && writes==1 && reads==0);
 setup();assert(read_version(&spi)==-ETIMEDOUT && writes==1 && reads==200);

 const u8 version[] = {176,0,176,4,14,2,0,3,12,12,160,118,71,5,59,60,6,0,0,0,0,41,176,1};
 const u8 stream[] = {176,0,0,0,5,0,0,225,176,1,176,0,176,4,14,2,0,3,12,12,160,118,71,5,59,60,6,0,0,0,0,41,176,1};
 for(unsigned chunk=1;chunk<=32;chunk++) {
   setup();
   for(unsigned pos=0;pos<sizeof(stream);pos+=chunk) {
     received=min(chunk,sizeof(stream)-pos);
     for(unsigned i=0;i<received;i++)payload[i]=stream[pos+i];
     version_reply();
   }
   assert(version_response && asic_version==0x4776a00c && rom_version==0x063c3b05 && patch_version==0);
 }
 setup();received=sizeof(version);for(unsigned i=0;i<received;i++)payload[i]=version[i];
 payload[received-3]^=1;assert(!version_reply());
 setup();received=2;payload[0]=0xb0;payload[1]=0;version_reply();
 for(unsigned round=0;round<8;round++){received=32;memset(payload,0xff,sizeof(payload));version_reply();}
 received=sizeof(version);for(unsigned i=0;i<received;i++)payload[i]=version[i];
 assert(version_reply() && asic_version==0x4776a00c);
 puts("49 GNSS framing, fragmentation, version, write, and timeout cases passed.");
}
'''.replace('REPLY',reply_c)
with tempfile.TemporaryDirectory(prefix='gnss-sync-test-') as td:
 p=Path(td);(p/'test.c').write_text(prefix+functions+suffix)
 subprocess.run(['clang','-std=c11','-Wall','-Wextra','-Werror',str(p/'test.c'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
