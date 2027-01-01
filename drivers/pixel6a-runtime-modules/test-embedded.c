/* SPDX-License-Identifier: MIT */
/* Test the public sequence and bounded restoration after an error. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
typedef uint32_t u32;
#include "embedded-sequence.h"

struct event { unsigned int kind, offset; u32 mask, value; };
struct mock {
    u32 parent, embedded, cmu[0x800 / 4];
    struct event events[128];
    unsigned int count, call, fail, fail_second;
};
#include "public-embedded-events.h"

static int call(struct mock *m)
{
    m->call++;
    return m->call == m->fail || m->call == m->fail_second ? -EIO : 0;
}

static void event(struct mock *m, unsigned int kind, unsigned int offset, u32 mask, u32 value)
{
    assert(m->count < 128);
    m->events[m->count++] = (struct event){ kind, offset, mask, value };
}

static int pmu_read(void *data, unsigned int offset, u32 *value)
{
    struct mock *m = data;
    int ret = call(m);
    assert(offset == 0x1e04 || offset == 0x2004);
    if (!ret)
        *value = offset == 0x1e04 ? m->parent : m->embedded;
    return ret;
}

static int pmu_update(void *data, unsigned int offset, u32 mask, u32 value)
{
    struct mock *m = data;
    int ret = call(m);
    assert(offset == 0x2000 && mask == 1 && value <= 1);
    if (!ret) {
        event(m, 1, offset, mask, value);
        m->embedded = value;
    }
    return ret;
}

static int pmu_atomic(void *data, unsigned int offset, u32 value)
{
    struct mock *m = data;
    int ret = call(m);
    assert(offset == 0x2020 && value == 2);
    if (!ret)
        event(m, 3, offset, 0xffffffff, value);
    return ret;
}

static int pmu_wait(void *data, unsigned int offset, bool on)
{
    struct mock *m = data;
    int ret = call(m);
    assert(offset == 0x2004);
    if (!ret) {
        assert(m->embedded == on);
        event(m, 2, offset, 1, on);
    }
    return ret;
}

static int cmu_read(void *data, unsigned int offset, u32 *value)
{
    struct mock *m = data;
    int ret = call(m);
    assert(m->parent == 1 && offset < 0x800 && !(offset & 3));
    if (!ret)
        *value = m->cmu[offset / 4];
    return ret;
}

static int cmu_update(void *data, unsigned int offset, u32 mask, u32 value)
{
    struct mock *m = data;
    int ret = call(m);
    assert(m->parent == 1 && offset < 0x800 && !(offset & 3));
    if (!ret) {
        m->cmu[offset / 4] = (m->cmu[offset / 4] & ~mask) | (value & mask);
        event(m, 0, offset, mask, value);
    }
    return ret;
}

static void delay(void *data, unsigned int usec)
{
    struct mock *m = data;
    assert(usec == 280);
    event(m, 4, 0, 0, usec);
}

static struct embedded_ops ops = { pmu_read, pmu_update, pmu_atomic, pmu_wait,
                                  cmu_read, cmu_update, delay, NULL };
static void reset(struct mock *m, struct embedded_state *state)
{
    memset(m, 0, sizeof(*m));
    memset(state, 0, sizeof(*state));
    m->parent = m->embedded = 1;
    for (unsigned int i = 0; i < 7; i++)
        m->cmu[embedded_offsets[i] / 4] = embedded_on_values[i];
    ops.data = m;
}

static void compare(struct mock *m, const struct event *expected, unsigned int count)
{
    assert(m->count == count);
    for (unsigned int i = 0; i < count; i++) {
        assert(m->events[i].kind == expected[i].kind);
        assert(m->events[i].offset == expected[i].offset);
        assert(m->events[i].mask == expected[i].mask);
        assert(m->events[i].value == expected[i].value);
    }
}

int main(void)
{
    struct mock m;
    struct embedded_state state;
    unsigned int cases = 0;
    reset(&m, &state);
    assert(embedded_power_off(&state, &ops) == 0);
    assert(m.parent == 1 && m.embedded == 0 && state.off_count == 1);
    compare(&m, public_off, sizeof(public_off) / sizeof(public_off[0]));
    unsigned int off_calls = m.call;
    m.count = 0;
    unsigned int on_start = m.call;
    assert(embedded_power_on(&state, &ops) == 0);
    assert(m.parent == 1 && m.embedded == 1 && state.on_count == 1);
    compare(&m, public_on, sizeof(public_on) / sizeof(public_on[0]));
    unsigned int on_calls = m.call - on_start;
    cases++;
    for (unsigned int fail = 1; fail <= off_calls; fail++) {
        reset(&m, &state);
        m.fail = fail;
        assert(embedded_power_off(&state, &ops) == -EIO);
        assert(m.parent == 1 && m.embedded == 1 && !state.blocked);
        assert(state.off_count == 0 && state.restore_error == 0);
        cases++;
    }
    for (unsigned int fail = 1; fail <= on_calls; fail++) {
        reset(&m, &state);
        assert(embedded_power_off(&state, &ops) == 0);
        m.fail = m.call + fail;
        assert(embedded_power_on(&state, &ops) == -EIO && state.blocked);
        assert(state.off_count == 1 && state.on_count == 0 && m.parent == 1);
        unsigned int count = m.call;
        int first = state.last_error;
        assert(embedded_power_on(&state, &ops) == -EIO && m.call == count);
        assert(embedded_power_off(&state, &ops) == -EIO && m.call == count);
        assert(state.last_error == first);
        cases++;
    }
    for (unsigned int index = 0; index < 7; index++) {
        reset(&m, &state);
        m.cmu[embedded_offsets[index] / 4] ^= embedded_masks[index];
        assert(embedded_power_off(&state, &ops) == -EOPNOTSUPP);
        assert(m.count == 0 && m.embedded == 1);
        cases++;
    }
    for (unsigned int profile = 1; profile < 4; profile++) {
        reset(&m, &state);
        if (profile & 1)
            m.cmu[embedded_offsets[0] / 4] = 0x10000001;
        if (profile & 2)
            m.cmu[embedded_offsets[2] / 4] = 0x10000001;
        assert(embedded_power_off(&state, &ops) == 0 && m.embedded == 0);
        m.count = 0;
        assert(embedded_power_on(&state, &ops) == 0 && m.embedded == 1);
        unsigned int native_calls = m.call;
        unsigned int extra = !!(profile & 1) + !!(profile & 2);
        assert(m.count == sizeof(public_on) / sizeof(public_on[0]) + extra);
        for (unsigned int i = 0; i < 7; i++)
            assert((m.cmu[embedded_offsets[i] / 4] & embedded_masks[i]) == state.saved[i]);
        cases++;
        for (unsigned int fail = 1; fail <= native_calls; fail++) {
            reset(&m, &state);
            if (profile & 1)
                m.cmu[embedded_offsets[0] / 4] = 0x10000001;
            if (profile & 2)
                m.cmu[embedded_offsets[2] / 4] = 0x10000001;
            m.fail = fail;
            int ret = embedded_power_off(&state, &ops);
            if (!ret)
                ret = embedded_power_on(&state, &ops);
            assert(ret == -EIO);
            assert(m.parent == 1 && state.off_count <= 1 && state.on_count <= 1);
            cases++;
        }
    }
    reset(&m, &state);
    m.parent = 0;
    assert(embedded_power_off(&state, &ops) == -EHOSTDOWN && m.count == 0);
    cases++;
    reset(&m, &state);
    m.embedded = 0;
    assert(embedded_power_off(&state, &ops) == -EHOSTDOWN && m.count == 0);
    cases++;
    reset(&m, &state);
    m.fail = 12;
    m.fail_second = 13;
    assert(embedded_power_off(&state, &ops) == -EIO && state.blocked);
    unsigned int calls = m.call;
    assert(embedded_power_off(&state, &ops) == -EIO && m.call == calls);
    cases++;
    puts("The public embedded G3D sequence and restoration checks pass.");
    printf("Cases: %u\n", cases);
}
