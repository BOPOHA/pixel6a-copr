/* SPDX-License-Identifier: GPL-2.0-only */
/* Check retained order, error data, and clock values across ring wrap. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
typedef uint64_t u64;
#include "gpu-event-log.h"
int main(void)
{
    struct gpu_event_log log = {0};
    assert(gpu_event_count(&log) == 0);
    for (unsigned int n = 1; n <= 1000; n++) {
        struct gpu_event event = {
            .boottime_ns = 1000000000000ULL + n * 1000000ULL,
            .event = n % 14 + 1, .phase = n % 6,
            .power = n % 4, .flags = n % 8, .error = -(int)n,
        };
        gpu_event_add(&log, event);
        unsigned int count = gpu_event_count(&log);
        assert(count == (n < GPU_EVENT_CAPACITY ? n : GPU_EVENT_CAPACITY));
        for (unsigned int i = 0; i < count; i++) {
            u64 seq = log.total - count + i + 1;
            const struct gpu_event *saved = &log.records[(seq - 1) % GPU_EVENT_CAPACITY];
            assert(saved->sequence == seq);
            assert(saved->boottime_ns == 1000000000000ULL + seq * 1000000ULL);
            assert(saved->error == -(int)seq && saved->power == seq % 4);
        }
    }
    struct gpu_event_log last_sleep = log;
    for (unsigned int n = 0; n < GPU_EVENT_CAPACITY * 3; n++)
        gpu_event_add(&log, (struct gpu_event){.event=GPU_CHILD_ON_BEGIN});
    assert(last_sleep.total == 1000 && log.total == 1096);
    for (unsigned int n = 0; n < GPU_EVENT_CAPACITY; n++) {
        const struct gpu_event *saved = &last_sleep.records[n];
        assert(saved->sequence <= 1000 && saved->sequence > 1000 - GPU_EVENT_CAPACITY);
        assert(saved->error == -(int)saved->sequence);
    }
    puts("GPU event order and data pass through 1000 inserts and ring wrap.");
}
