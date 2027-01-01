/* SPDX-License-Identifier: GPL-2.0-only */
/* Record completed owner transitions. Do not read hardware in PM markers. */
static struct gpu_event_log event_log, sleep_event_log;
static DEFINE_RAW_SPINLOCK(event_lock);
static unsigned int event_phase;
static bool event_parent_on = true, event_child_on = true;

static void gpu_trace_event(enum gpu_event_id event, int ret)
{
    struct gpu_event record;
    unsigned long flags;

    if (!trace)
        return;
    record.event = event;
    record.error = ret;
    raw_spin_lock_irqsave(&event_lock, flags);
    record.boottime_ns = ktime_get_boottime_ns();
    if (!ret) {
        if (event == GPU_PARENT_ON_END) event_parent_on = true;
        if (event == GPU_PARENT_OFF_END) event_parent_on = false;
        if (event == GPU_CHILD_ON_END) event_child_on = true;
        if (event == GPU_CHILD_OFF_END) event_child_on = false;
    }
    record.phase = READ_ONCE(event_phase);
    record.power = event_parent_on | (event_child_on << 1);
    record.flags = READ_ONCE(parent_state.clocks_active) |
                   (READ_ONCE(parent_state.blocked) << 1) |
                   (READ_ONCE(state.blocked) << 2);
    gpu_event_add(&event_log, record);
    if (event == GPU_PM_POST)
        sleep_event_log = event_log;
    raw_spin_unlock_irqrestore(&event_lock, flags);
}

static int events_read(char *buffer, bool last_sleep)
{
    struct gpu_event_log snapshot;
    unsigned long flags;
    unsigned int count, index;
    int length;

    raw_spin_lock_irqsave(&event_lock, flags);
    snapshot = last_sleep ? sleep_event_log : event_log;
    raw_spin_unlock_irqrestore(&event_lock, flags);
    count = gpu_event_count(&snapshot);
    length = sysfs_emit(buffer,
        "version=1 trace=%u total=%llu retained=%u power=owner_completed_state\n",
        trace, snapshot.total, count);
    for (index = 0; index < count; index++) {
        u64 sequence = snapshot.total - count + index + 1;
        const struct gpu_event *record =
            &snapshot.records[(sequence - 1) % GPU_EVENT_CAPACITY];
        length += sysfs_emit_at(buffer, length, "%llu %llu %u %u %d %u %u\n",
            record->sequence, record->boottime_ns, record->event,
            record->phase, record->error, record->power, record->flags);
    }
    return length;
}
static int events_get(char *buffer, const struct kernel_param *unused)
{
    return events_read(buffer, false);
}
static int sleep_events_get(char *buffer, const struct kernel_param *unused)
{
    return events_read(buffer, true);
}
static const struct kernel_param_ops sleep_events_ops = { .get = sleep_events_get };
module_param_cb(sleep_events, &sleep_events_ops, NULL, 0400);
static const struct kernel_param_ops events_ops = { .get = events_get };
module_param_cb(events, &events_ops, NULL, 0400);

static int gpu_pm_notify(struct notifier_block *unused,
                         unsigned long event, void *data)
{
    if (event == PM_SUSPEND_PREPARE) {
        WRITE_ONCE(event_phase, 1);
        gpu_trace_event(GPU_PM_PREPARE, 0);
    } else if (event == PM_POST_SUSPEND) {
        gpu_trace_event(GPU_PM_POST, 0);
        WRITE_ONCE(event_phase, 0);
    }
    return NOTIFY_OK;
}
static struct notifier_block gpu_pm_notifier = { .notifier_call = gpu_pm_notify };

static int provider_suspend_late(struct device *dev)
{
    WRITE_ONCE(event_phase, 2);
    gpu_trace_event(GPU_PROVIDER_SUSPEND_LATE, 0);
    return 0;
}
static int provider_suspend_noirq(struct device *dev)
{
    WRITE_ONCE(event_phase, 3);
    gpu_trace_event(GPU_PROVIDER_SUSPEND_NOIRQ, 0);
    return 0;
}
static int provider_resume_noirq(struct device *dev)
{
    WRITE_ONCE(event_phase, 4);
    gpu_trace_event(GPU_PROVIDER_RESUME_NOIRQ, 0);
    return 0;
}
static int provider_resume_early(struct device *dev)
{
    WRITE_ONCE(event_phase, 5);
    gpu_trace_event(GPU_PROVIDER_RESUME_EARLY, 0);
    return 0;
}
static const struct dev_pm_ops provider_pm_ops = {
    SET_LATE_SYSTEM_SLEEP_PM_OPS(provider_suspend_late, provider_resume_early)
    SET_NOIRQ_SYSTEM_SLEEP_PM_OPS(provider_suspend_noirq, provider_resume_noirq)
};
