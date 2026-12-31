/* SPDX-License-Identifier: GPL-2.0-only */
/* Test the actual bounded receive helper without a modem. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
typedef uint8_t u8;
typedef struct { int value; } atomic_t;
#define ATOMIC_INIT(x) {x}
#define module_param(...)
#define MODULE_PARM_DESC(...)
#define READ_ONCE(x) (x)
static void atomic_inc(atomic_t *a) { a->value++; }
static void atomic_set(atomic_t *a, int v) { a->value=v; }
static int atomic_read(atomic_t *a) { return a->value; }
static bool atomic_add_unless(atomic_t *a, int n, int unless) {
    if(a->value==unless) return false;
    a->value+=n; return true;
}
enum {IPC_FMT=0, IPC_RFS=1, PROTOCOL_SIT=1, PROTOCOL_SIPC=2, EXYNOS_HEADER_SIZE=12};
struct link_device {int protocol;};
struct io_device {int format;};
struct skbuff_private {bool lnk_hdr;};
struct sk_buff { unsigned int len; const unsigned char *data; struct skbuff_private priv;};
#define skbpriv(skb) (&(skb)->priv)
static int reads, clocks, logs, copy_failure;
static char output[256];
static int skb_copy_bits(const struct sk_buff *skb, int offset, void *dst, int size) {
    reads++; assert(size==8 && offset>=0 && offset+size<=(int)skb->len);
    if(copy_failure) return -1;
    memcpy(dst,skb->data+offset,size); return 0;
}
static unsigned long long ktime_get_boot_fast_ns(void) {clocks++; return 3500000000ULL;}
static void fake_log(const char *fmt, ...) {
    va_list ap; va_start(ap,fmt); vsnprintf(output,sizeof(output),fmt,ap); va_end(ap); logs++;
}
#define mif_info fake_log
#include "cpif-wake-rx.h"
static void reset(void) {
    reads=clocks=logs=copy_failure=0; output[0]=0;
    atomic_set(&wake_rx_budget,0); atomic_set(&wake_rx_event,0);
    wake_rx_trace=false;
}
int main(void) {
    unsigned char packet[40]={0};
    struct link_device ld={PROTOCOL_SIT};
    struct io_device iod={IPC_FMT};
    struct sk_buff skb={sizeof(packet),packet,{true}};
    packet[12]=1; packet[14]=2; packet[15]=9; packet[16]=28;
    memcpy(packet+20,"PRIVATE_PAYLOAD",15);
    reset(); cpif_wake_rx_arm(); trace_wake_rx(&ld,&skb,&iod,245);
    assert(!reads && !clocks && !logs && !wake_rx_budget.value);
    wake_rx_trace=true; cpif_wake_rx_arm(); trace_wake_rx(&ld,&skb,&iod,245);
    assert(reads==1 && logs==1 && clocks==1 && wake_rx_budget.value==15);
    assert(strstr(output,"sit_valid=1 type=1 id=0x0902"));
    assert(!strstr(output,"PRIVATE"));
    for(int i=0;i<20;i++) trace_wake_rx(&ld,&skb,&iod,245);
    assert(logs==16 && reads==16 && clocks==16 && !wake_rx_budget.value);
    cpif_wake_rx_arm(); assert(wake_rx_event.value==2 && wake_rx_budget.value==16);
    iod.format=IPC_RFS; reads=0; trace_wake_rx(&ld,&skb,&iod,41);
    assert(!reads && strstr(output,"channel=41") && strstr(output,"sit_valid=0"));
    iod.format=IPC_FMT; ld.protocol=PROTOCOL_SIPC; trace_wake_rx(&ld,&skb,&iod,245); assert(!reads);
    ld.protocol=PROTOCOL_SIT; skb.len=19; trace_wake_rx(&ld,&skb,&iod,245); assert(!reads);
    skb.len=sizeof(packet); copy_failure=1; trace_wake_rx(&ld,&skb,&iod,245);
    assert(reads==1 && strstr(output,"sit_valid=0 type=0 id=0x0000")); copy_failure=0;
    packet[12]=3; trace_wake_rx(&ld,&skb,&iod,245); assert(strstr(output,"sit_valid=0"));
    packet[12]=1; packet[16]=7; trace_wake_rx(&ld,&skb,&iod,245); assert(strstr(output,"sit_valid=0"));
    packet[16]=29; trace_wake_rx(&ld,&skb,&iod,245); assert(strstr(output,"sit_valid=0"));
    skb.priv.lnk_hdr=false; memcpy(packet,packet+12,8); packet[4]=40;
    trace_wake_rx(&ld,&skb,&iod,245); assert(strstr(output,"sit_valid=1 type=1 id=0x0902"));
    int prior=logs; wake_rx_trace=false; trace_wake_rx(&ld,&skb,&iod,245); assert(logs==prior);
    puts("Bounded CP receive checks passed: disable, budget, header, short read, and payload exclusion.");
}
