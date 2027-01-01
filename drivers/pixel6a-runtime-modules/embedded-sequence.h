/* SPDX-License-Identifier: GPL-2.0-only */
/* Use the complete public embedded G3D sequence. Keep the parent powered. */
#ifndef PIXEL6A_EMBEDDED_SEQUENCE_H
#define PIXEL6A_EMBEDDED_SEQUENCE_H

static const unsigned int embedded_offsets[] = { 0x144, 0x140, 0x184, 0x180, 0x600, 0x610, 0x620 };
static const u32 embedded_masks[] = { 0xffffffff, 0x10, 0xffffffff, 0x10, 0x10, 0x10, 0x10 };
static const u32 embedded_on_values[] = { 0x30000003, 0x10, 0x30000003, 0x10, 0x10, 0x10, 0x10 };

struct embedded_ops {
    int (*pmu_read)(void *, unsigned int, u32 *);
    int (*pmu_update)(void *, unsigned int, u32, u32);
    int (*pmu_atomic_set)(void *, unsigned int, u32);
    int (*pmu_wait)(void *, unsigned int, bool);
    int (*cmu_read)(void *, unsigned int, u32 *);
    int (*cmu_update)(void *, unsigned int, u32, u32);
    void (*delay)(void *, unsigned int);
    void *data;
};

struct embedded_state {
    u32 saved[7];
    bool saved_valid, blocked;
    int last_error, restore_error;
    unsigned int on_count, off_count;
};

static int embedded_parent(const struct embedded_ops *ops)
{
    u32 value;
    int ret = ops->pmu_read(ops->data, 0x1e04, &value);
    return ret ?: ((value & 1) ? 0 : -EHOSTDOWN);
}

static int embedded_snapshot(struct embedded_state *state, const struct embedded_ops *ops)
{
    u32 value;
    unsigned int index;
    int ret = embedded_parent(ops);

    if (ret)
        return ret;
    ret = ops->pmu_read(ops->data, 0x2004, &value);
    if (ret || !(value & 1))
        return ret ?: -EHOSTDOWN;
    state->saved_valid = false;
    for (index = 0; index < 7; index++) {
        ret = ops->cmu_read(ops->data, embedded_offsets[index], &value);
        if (ret)
            return ret;
        state->saved[index] = value & embedded_masks[index];
        if (state->saved[index] != embedded_on_values[index] &&
            !((index == 0 || index == 2) && state->saved[index] == 0x10000001))
            return -EOPNOTSUPP;
    }
    state->saved_valid = true;
    return 0;
}

static int embedded_restore(struct embedded_state *state, const struct embedded_ops *ops)
{
    u32 value;
    unsigned int index;
    int ret = embedded_parent(ops);

    if (ret)
        return ret;
    if (!state->saved_valid)
        return -ENODATA;
    for (index = 0; index < 7; index++) {
        ret = ops->cmu_update(ops->data, embedded_offsets[index],
                              embedded_masks[index], embedded_on_values[index]);
        if (ret)
            return ret;
    }
    ret = ops->pmu_atomic_set(ops->data, 0x2020, 2);
    if (ret)
        return ret;
    ops->delay(ops->data, 0x118);
    ret = ops->pmu_update(ops->data, 0x2000, 1, 1);
    if (ret)
        return ret;
    ret = ops->pmu_wait(ops->data, 0x2004, true);
    if (ret)
        return ret;
    /* Preserve the native PLL policy after the complete stock startup. */
    for (index = 0; index <= 2; index += 2) {
        if (state->saved[index] == embedded_on_values[index])
            continue;
        ret = ops->cmu_update(ops->data, embedded_offsets[index],
                              embedded_masks[index], state->saved[index]);
        if (ret)
            return ret;
    }
    for (index = 0; index < 7; index++) {
        ret = ops->cmu_read(ops->data, embedded_offsets[index], &value);
        if (ret)
            return ret;
        if ((value & embedded_masks[index]) != state->saved[index])
            return -EUCLEAN;
    }
    state->on_count++;
    return 0;
}

static int embedded_power_on(struct embedded_state *state, const struct embedded_ops *ops)
{
    int ret;

    if (state->blocked)
        return -EIO;
    ret = embedded_restore(state, ops);
    state->last_error = ret;
    if (ret)
        state->blocked = true;
    return ret;
}

static int embedded_power_off(struct embedded_state *state, const struct embedded_ops *ops)
{
    static const unsigned int order[] = { 4, 5, 6, 1, 0, 3, 2 };
    unsigned int step, index;
    int ret;

    if (state->blocked)
        return -EIO;
    ret = embedded_snapshot(state, ops);
    if (ret)
        goto out;
    ret = ops->pmu_update(ops->data, 0x2000, 1, 0);
    if (!ret)
        ret = ops->pmu_wait(ops->data, 0x2004, false);
    for (step = 0; !ret && step < 7; step++) {
        index = order[step];
        ret = ops->cmu_update(ops->data, embedded_offsets[index],
                              embedded_masks[index], embedded_masks[index] == 0xffffffff ? 0x10000001 : 0);
    }
    if (ret) {
        state->restore_error = embedded_restore(state, ops);
        if (state->restore_error)
            state->blocked = true;
    } else {
        state->off_count++;
    }
out:
    state->last_error = ret;
    return ret;
}

#endif
