/* SPDX-License-Identifier: GPL-2.0-only */
/* Test the actual read-only snapshot without an ACPM device. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
typedef uint32_t u32;
struct mutex { bool locked; };
struct queue { u32 *front, *rear; };
struct acpm_chan {
    struct queue tx, rx;
    struct mutex tx_lock, rx_lock;
    unsigned int qlen, id;
    unsigned long bitmap_seqnum[1];
};
struct acpm_info { struct acpm_chan *chans; unsigned int num_chans; };
struct seq_file { void *private; };
#define READ_ONCE(value) (value)
#define DEFINE_SHOW_ATTRIBUTE(name)
static int reads, change;
static u32 *moving;
static char output[2048];
static bool mutex_is_locked(struct mutex *lock) { return lock->locked; }
static u32 readl(u32 *pointer) {
    reads++;
    if (pointer == moving && change == 1) return ((reads - 1) / 4) & 1;
    if (pointer == moving && change == 2 && reads == 1) return 1;
    return *pointer;
}
static void seq_printf(struct seq_file *file, const char *format, ...) {
    va_list args;
    va_start(args, format);
    size_t length = strlen(output);
    vsnprintf(output + length, sizeof(output) - length, format, args);
    va_end(args);
}
static void seq_puts(struct seq_file *file, const char *text) {
    seq_printf(file, "%s", text);
}
#include "acpm-ipc-snapshot.h"
int main(void) {
    for (int test = 0; test < 14; test++) {
        u32 positions[4] = {0};
        struct acpm_chan channel = {
            .tx = {positions, positions + 1}, .rx = {positions + 2, positions + 3},
            .qlen = 4, .id = 7,
        };
        struct acpm_info info = {&channel, 1};
        struct seq_file file = {&info};
        int expected = 0;
        reads = change = 0; moving = positions; output[0] = 0;
        switch (test) {
        case 0: break;
        case 1: channel.bitmap_seqnum[0] = 1; break;
        case 2: positions[0] = 1; break;
        case 3: positions[2] = 1; break;
        case 4: channel.tx_lock.locked = true; break;
        case 5: channel.rx_lock.locked = true; break;
        case 6: positions[0] = 4; expected = -EPROTO; break;
        case 7: positions[3] = 4; expected = -EPROTO; break;
        case 8: channel.qlen = 1; expected = -EINVAL; break;
        case 9: channel.rx.rear = NULL; expected = -EINVAL; break;
        case 10: info.num_chans = 0; expected = -EPROTO; break;
        case 11: info.num_chans = 33; expected = -EPROTO; break;
        case 12: change = 1; expected = -EAGAIN; break;
        case 13: change = 2; break;
        }
        assert(acpm_ipc_show(&file, NULL) == (test == 10 || test == 11 ? expected : 0));
        if (expected && test != 10 && test != 11) {
            assert(strstr(output, "valid=0 error="));
            assert(!strstr(output, "busy=0") && !strstr(output, "valid=1"));
        }
        if (!expected) {
            assert(strstr(output, "scope=per_channel"));
            assert(strstr(output, "channel=7 slots=4"));
            assert(strstr(output, test >= 1 && test <= 5 ? "busy=1" : "busy=0"));
        }
        if (test >= 8 && test <= 11) assert(!reads);
        if (test == 12) assert(reads == 24);
        if (test == 13) assert(reads == 16);
        assert(!strstr(output, "payload") && !strstr(output, "0x"));
    }
    {
        u32 positions[4]={0};
        struct acpm_chan channels[2]={
            {.qlen=0,.id=0},
            {.tx={positions,positions+1},.rx={positions+2,positions+3},.qlen=4,.id=1},
        };
        struct acpm_info info={channels,2};
        struct seq_file file={&info};
        reads=change=0;moving=NULL;output[0]=0;
        assert(!acpm_ipc_show(&file,NULL));
        assert(strstr(output,"channel=0 slots=0 valid=0 error=-22"));
        assert(strstr(output,"channel=1 slots=4 valid=1 tx=0/0 rx=0/0"));
        assert(reads==8);
        assert(strstr(output,"busy=0"));
    }
    puts("15 actual ACPM snapshot cases pass.");
}
