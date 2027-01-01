/* SPDX-License-Identifier: GPL-2.0-only */
/* Preserve the stock parent sequence and check each restore. */
#ifndef PIXEL6A_PARENT_SEQUENCE_H
#define PIXEL6A_PARENT_SEQUENCE_H

enum parent_operation { PARENT_SAVE, PARENT_READ, PARENT_SKIP, PARENT_WAIT };
struct parent_register {
    enum parent_operation operation;
    unsigned int region, offset;
    u32 mask, value;
    unsigned int condition_offset;
    u32 condition_mask, condition_value;
};
#include "parent-table.h"

struct parent_ops {
    int (*pmu_read)(void *, unsigned int, u32 *);
    int (*pmu_update)(void *, unsigned int, u32, u32);
    int (*pmu_wait)(void *, unsigned int, bool);
    int (*register_read)(void *, unsigned int, unsigned int, u32 *);
    int (*register_write)(void *, unsigned int, unsigned int, u32, u32);
    int (*register_wait)(void *, unsigned int, unsigned int, u32, u32);
    int (*secure)(void *, bool);
    int (*clocks_on)(void *);
    void (*clocks_off)(void *);
    void *data;
};
struct parent_state {
    u32 saved[ARRAY_SIZE(parent_registers)];
    bool saved_valid, secure_saved, blocked, clocks_active;
    int last_error, restore_error;
    unsigned int off_count, on_count;
    bool mismatch_valid;
    unsigned int mismatch_index;
    u32 mismatch_expected, mismatch_actual;
};

static int parent_child_off(const struct parent_ops *ops)
{
    u32 value;
    int ret = ops->pmu_read(ops->data, 0x2004, &value);
    return ret ?: ((value & 1) ? -EBUSY : 0);
}
static int parent_snapshot(struct parent_state *state, const struct parent_ops *ops)
{
    unsigned int index;
    u32 value;
    int ret = parent_child_off(ops);

    state->saved_valid = false;
    if (ret)
        return ret;
    ret = ops->pmu_read(ops->data, 0x1e04, &value);
    if (ret || !(value & 1) || !state->clocks_active)
        return ret ?: -EHOSTDOWN;
    for (index = 0; index < ARRAY_SIZE(parent_registers); index++) {
        const struct parent_register *r = &parent_registers[index];
        if (r->operation != PARENT_SAVE && r->operation != PARENT_READ)
            continue;
        /* The stock interpreter does not test conditions for these reads. */
        ret = ops->register_read(ops->data, r->region, r->offset, &value);
        if (ret)
            return ret;
        if (r->operation == PARENT_SAVE)
            state->saved[index] = value & r->mask;
    }
    state->saved_valid = true;
    return 0;
}
static int parent_restore_registers(struct parent_state *state, const struct parent_ops *ops)
{
    unsigned int index;
    bool skip = false;
    u32 value;
    int ret;

    if (!state->saved_valid)
        return -ENODATA;
    for (index = 0; index < ARRAY_SIZE(parent_registers); index++) {
        const struct parent_register *r = &parent_registers[index];
        if (skip) {
            skip = false;
            continue;
        }
        switch (r->operation) {
        case PARENT_SAVE:
            ret = ops->register_write(ops->data, r->region, r->offset, r->mask, state->saved[index]);
            break;
        case PARENT_READ:
            ret = 0;
            break;
        case PARENT_SKIP:
            ret = ops->register_read(ops->data, r->region, r->offset, &value);
            if (!ret)
                skip = (value & r->mask) == r->value;
            break;
        case PARENT_WAIT:
            if (r->condition_offset) {
                ret = ops->pmu_read(ops->data, r->condition_offset, &value);
                if (ret)
                    return ret;
                if ((value & r->condition_mask) != r->condition_value)
                    continue;
            }
            ret = ops->register_wait(ops->data, r->region, r->offset, r->mask, r->value);
            break;
        default:
            return -EINVAL;
        }
        if (ret)
            return ret;
    }
    return 0;
}
static int parent_restore(struct parent_state *state, const struct parent_ops *ops)
{
    unsigned int index;
    u32 value, mask;
    int ret;

    if (!state->saved_valid || !state->secure_saved)
        return -ENODATA;
    ret = parent_child_off(ops);
    if (ret)
        return ret;
    if (!state->clocks_active) {
        ret = ops->clocks_on(ops->data);
        if (ret)
            return ret;
        state->clocks_active = true;
    }
    ret = ops->pmu_update(ops->data, 0x1e00, 1, 1);
    if (!ret)
        ret = ops->pmu_wait(ops->data, 0x1e04, true);
    if (!ret)
        ret = ops->secure(ops->data, true);
    if (!ret) {
        state->secure_saved = false;
        ret = parent_restore_registers(state, ops);
    }
    if (ret)
        return ret;
    /* cmucal-sfr.c defines PLL_CON3 bit 29 as STABLE, not configuration. */
    for (index = 0; index < ARRAY_SIZE(parent_registers); index++) {
        const struct parent_register *r = &parent_registers[index];
        if (r->operation != PARENT_SAVE)
            continue;
        mask = r->mask;
        if (r->region == 0 && (r->offset == 0x14c || r->offset == 0x18c)) {
            mask &= ~0x20000000u;
            if (state->saved[index] & 0x80000000u) {
                ret = ops->register_wait(ops->data, r->region, r->offset,
                                         0x20000000u, 0x20000000u);
                if (ret)
                    return ret;
            }
        }
        ret = ops->register_read(ops->data, r->region, r->offset, &value);
        if (ret)
            return ret;
        if ((value & mask) != (state->saved[index] & mask)) {
            /* Keep the first failed check until reboot. */
            if (!state->mismatch_valid) {
                state->mismatch_valid = true;
                state->mismatch_index = index;
                state->mismatch_expected = state->saved[index];
                state->mismatch_actual = value;
            }
            return -EUCLEAN;
        }
    }
    return 0;
}
static int parent_power_on(struct parent_state *state, const struct parent_ops *ops)
{
    int ret;
    if (state->blocked)
        return -EIO;
    ret = parent_restore(state, ops);
    state->last_error = ret;
    if (ret)
        state->blocked = true;
    else
        state->on_count++;
    return ret;
}
static int parent_power_off(struct parent_state *state, const struct parent_ops *ops)
{
    int ret;
    if (state->blocked)
        return -EIO;
    ret = parent_snapshot(state, ops);
    if (ret)
        goto out;
    ret = ops->secure(ops->data, false);
    if (ret) {
        /* A failed secure save has no matching restore. Keep clocks on. */
        state->blocked = true;
        goto out;
    }
    state->secure_saved = true;
    ret = ops->pmu_update(ops->data, 0x1e00, 1, 0);
    if (!ret)
        ret = ops->pmu_wait(ops->data, 0x1e04, false);
    if (ret) {
        state->restore_error = parent_restore(state, ops);
        if (state->restore_error)
            state->blocked = true;
    } else {
        ops->clocks_off(ops->data);
        state->clocks_active = false;
        state->off_count++;
    }
out:
    state->last_error = ret;
    return ret;
}
#endif
