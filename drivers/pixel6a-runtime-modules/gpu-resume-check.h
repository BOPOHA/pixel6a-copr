/* SPDX-License-Identifier: GPL-2.0-only */
/* Check physical power before the consumer accesses GPU registers. */
static int gpu_resume_ready(bool ready, const struct embedded_state *child,
                            const struct parent_state *parent,
                            const struct embedded_ops *ops)
{
    u32 value;
    int ret;

    if (!ready)
        return -ENODEV;
    if (parent->blocked || child->blocked)
        return parent->blocked ? (parent->last_error ?: -EIO) :
                                 (child->last_error ?: -EIO);
    if (!parent->clocks_active)
        return -EHOSTDOWN;
    ret = ops->pmu_read(ops->data, 0x1e04, &value);
    if (ret || !(value & 1))
        return ret ?: -EHOSTDOWN;
    ret = ops->pmu_read(ops->data, 0x2004, &value);
    return ret ?: ((value & 1) ? 0 : -EHOSTDOWN);
}
