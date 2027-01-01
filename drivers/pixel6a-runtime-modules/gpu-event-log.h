/* SPDX-License-Identifier: GPL-2.0-only */
/* Keep bounded transition records. The caller supplies the lock and time. */
#ifndef PIXEL6A_GPU_EVENT_LOG_H
#define PIXEL6A_GPU_EVENT_LOG_H
#define GPU_EVENT_CAPACITY 32
enum gpu_event_id {
    GPU_PARENT_ON_BEGIN = 1, GPU_PARENT_ON_END,
    GPU_PARENT_OFF_BEGIN, GPU_PARENT_OFF_END,
    GPU_CHILD_ON_BEGIN, GPU_CHILD_ON_END,
    GPU_CHILD_OFF_BEGIN, GPU_CHILD_OFF_END,
    GPU_PM_PREPARE, GPU_PM_POST,
    GPU_PROVIDER_SUSPEND_LATE, GPU_PROVIDER_SUSPEND_NOIRQ,
    GPU_PROVIDER_RESUME_NOIRQ, GPU_PROVIDER_RESUME_EARLY,
};
struct gpu_event {
    u64 sequence, boottime_ns;
    unsigned int event, phase, power, flags;
    int error;
};
struct gpu_event_log {
    u64 total;
    struct gpu_event records[GPU_EVENT_CAPACITY];
};
static void gpu_event_add(struct gpu_event_log *log, struct gpu_event event)
{
    event.sequence = ++log->total;
    log->records[(event.sequence - 1) % GPU_EVENT_CAPACITY] = event;
}
static unsigned int gpu_event_count(const struct gpu_event_log *log)
{
    return log->total < GPU_EVENT_CAPACITY ? log->total : GPU_EVENT_CAPACITY;
}
#endif
