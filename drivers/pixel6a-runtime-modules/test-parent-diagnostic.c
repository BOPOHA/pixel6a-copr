/* SPDX-License-Identifier: MIT */
/* Test descriptor order, child guards, and bounded error restoration. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
typedef uint32_t u32;
#define ARRAY_SIZE(a) (sizeof(a) / sizeof((a)[0]))
#include "parent-sequence.h"

struct event { unsigned int operation, region, offset; u32 mask, value; };
struct mock {
    u32 parent, child, cmu[0x8000 / 4], sysreg[0x1000 / 4];
    unsigned int calls, fail, second_fail, events, clocks, waits;
    bool secure_saved, corrupt, pll_stable, pll_timeout;
    unsigned int write_count, corrupt_offset;
    struct event history[1024];
};
static struct parent_ops ops;
static int operation(struct mock *m)
{
    m->calls++;
    return m->calls == m->fail || m->calls == m->second_fail ? -EIO : 0;
}
static void event(struct mock *m, unsigned int op, unsigned int region,
                  unsigned int offset, u32 mask, u32 value)
{
    assert(m->events < ARRAY_SIZE(m->history));
    m->history[m->events++] = (struct event){op, region, offset, mask, value};
}
static int pmu_read(void *data, unsigned int offset, u32 *value)
{
    struct mock *m = data;
    assert(offset == 0x1e04 || offset == 0x2004);
    int ret = operation(m);
    if (!ret)
        *value = offset == 0x1e04 ? m->parent : m->child;
    return ret;
}
static int pmu_update(void *data, unsigned int offset, u32 mask, u32 value)
{
    struct mock *m = data;
    assert(offset == 0x1e00 && mask == 1 && value <= 1 && !m->child && m->clocks);
    if (!value)
        assert(m->secure_saved);
    int ret = operation(m);
    if (!ret) {
        m->parent = value;
        event(m, 1, 0, offset, mask, value);
        if (!value) {
            memset(m->cmu, 0, sizeof(m->cmu));
            memset(m->sysreg, 0, sizeof(m->sysreg));
        }
    }
    return ret;
}
static int pmu_wait(void *data, unsigned int offset, bool on)
{
    struct mock *m = data;
    assert(offset == 0x1e04 && m->parent == on);
    int ret = operation(m);
    if (!ret)
        event(m, 2, 0, offset, 1, on);
    return ret;
}
static u32 *address(struct mock *m, unsigned int region, unsigned int offset)
{
    assert(m->parent && m->clocks && !(offset & 3));
    assert(region < 2 && offset < (region ? sizeof(m->sysreg) : sizeof(m->cmu)));
    return (region ? m->sysreg : m->cmu) + offset / 4;
}
static int register_read(void *data, unsigned int region, unsigned int offset, u32 *value)
{
    struct mock *m = data;
    u32 *reg = address(m, region, offset);
    int ret = operation(m);
    if (!ret) {
        *value = *reg;
        if (m->corrupt && m->write_count >= 37 && region == 0 && offset == m->corrupt_offset)
            *value ^= 1;
        event(m, 3, region, offset, 0xffffffff, *value);
    }
    return ret;
}
static int register_write(void *data, unsigned int region, unsigned int offset, u32 mask, u32 value)
{
    struct mock *m = data;
    u32 *reg = address(m, region, offset);
    assert(!m->secure_saved);
    int ret = operation(m);
    if (!ret) {
        *reg = (*reg & ~mask) | (value & mask);
        m->write_count++;
        if (m->pll_stable && region == 0 && (offset == 0x14c || offset == 0x18c))
            *reg |= 0x20000000u;
        event(m, 4, region, offset, mask, value);
    }
    return ret;
}
static int register_wait(void *data, unsigned int region, unsigned int offset, u32 mask, u32 value)
{
    struct mock *m = data;
    u32 *reg = address(m, region, offset);
    int ret = operation(m);
    if (m->pll_timeout && region == 0 && (offset == 0x14c || offset == 0x18c))
        return -ETIMEDOUT;
    if (!ret) {
        assert((*reg & mask) == value);
        m->waits++;
        event(m, 5, region, offset, mask, value);
    }
    return ret;
}
static int secure(void *data, bool on)
{
    struct mock *m = data;
    assert(m->parent && m->clocks);
    int ret = operation(m);
    if (!ret) {
        m->secure_saved = !on;
        event(m, 6, 0, 0x1c410204, 2, on);
    }
    return ret;
}
static int clocks_on(void *data)
{
    struct mock *m = data;
    assert(!m->clocks);
    int ret = operation(m);
    if (!ret) {
        m->clocks++;
        event(m, 7, 0, 0, 0, 1);
    }
    return ret;
}
static void clocks_off(void *data)
{
    struct mock *m = data;
    assert(!m->parent && m->clocks == 1);
    m->clocks--;
    event(m, 7, 0, 0, 0, 0);
}
static void reset(struct mock *m, struct parent_state *state)
{
    memset(m, 0, sizeof(*m));
    memset(state, 0, sizeof(*state));
    m->parent = m->clocks = 1;
    state->clocks_active = true;
    for (unsigned int i = 0; i < ARRAY_SIZE(parent_registers); i++) {
        const struct parent_register *r = &parent_registers[i];
        *address(m, r->region, r->offset) = 0x55000000u | r->offset;
    }
    ops = (struct parent_ops){pmu_read, pmu_update, pmu_wait,
                             register_read, register_write, register_wait,
                             secure, clocks_on, clocks_off, m};
}
static unsigned int writes(const struct mock *m)
{
    unsigned int count = 0;
    for (unsigned int i = 0; i < m->events; i++)
        count += m->history[i].operation == 4;
    return count;
}
int main(void)
{
    struct mock m;
    struct parent_state state;
    unsigned int cases = 0;
    reset(&m, &state);
    assert(parent_power_off(&state, &ops) == 0);
    assert(!m.parent && !m.child && !m.clocks && state.off_count == 1 && state.saved_valid);
    unsigned int off_calls = m.calls;
    unsigned int on_start = m.calls;
    assert(parent_power_on(&state, &ops) == 0);
    unsigned int on_calls = m.calls - on_start;
    assert(m.parent && !m.child && m.clocks == 1 && state.on_count == 1 && !state.blocked);
    assert(writes(&m) == 37 && m.waits == 0);
    cases++;
    for (unsigned int i = 1; i <= off_calls; i++) {
        reset(&m, &state);
        m.fail = i;
        assert(parent_power_off(&state, &ops) == -EIO);
        assert(m.parent && m.clocks == 1 && !state.off_count);
        assert(state.blocked == (i == off_calls - 2));
        if (state.blocked) {
            unsigned int count = m.calls;
            assert(!m.secure_saved && !m.write_count);
            assert(parent_power_on(&state, &ops) == -EIO && m.calls == count);
            assert(parent_power_off(&state, &ops) == -EIO && m.calls == count);
        }
        assert(state.restore_error == 0);
        cases++;
    }
    for (unsigned int i = 1; i <= on_calls; i++) {
        reset(&m, &state);
        assert(parent_power_off(&state, &ops) == 0);
        m.fail = m.calls + i;
        assert(parent_power_on(&state, &ops) == -EIO);
        assert(state.blocked && !state.on_count);
        unsigned int count = m.calls;
        assert(parent_power_off(&state, &ops) == -EIO && m.calls == count);
        cases++;
    }
    reset(&m, &state);
    m.child = 1;
    assert(parent_power_off(&state, &ops) == -EBUSY && !m.events);
    cases++;
    reset(&m, &state);
    state.clocks_active = false;
    assert(parent_power_off(&state, &ops) == -EHOSTDOWN && !m.events);
    cases++;
    reset(&m, &state);
    m.parent = 0;
    assert(parent_power_off(&state, &ops) == -EHOSTDOWN && !m.events);
    cases++;
    reset(&m, &state);
    assert(parent_power_on(&state, &ops) == -ENODATA && !m.events);
    cases++;
    reset(&m, &state);
    assert(parent_snapshot(&state, &ops) == 0);
    /* A saved enabled PLL checks its lock only when the stock condition matches. */
    state.saved[14] |= 0xa0000000u;
    state.saved[15] |= 0xa0000000u;
    assert(parent_restore_registers(&state, &ops) == 0 && m.waits == 0);
    cases++;
    m.child = 1;
    assert(parent_restore_registers(&state, &ops) == 0 && m.waits == 2);
    cases++;
    for (unsigned int fail = off_calls - 1; fail <= off_calls; fail++) {
        for (unsigned int failure = 1; failure <= on_calls - 1; failure++) {
            reset(&m, &state);
            m.fail = fail;
            m.second_fail = fail + failure;
            assert(parent_power_off(&state, &ops) == -EIO);
            assert(state.blocked && state.restore_error == -EIO);
            unsigned int count = m.calls;
            assert(parent_power_off(&state, &ops) == -EIO && m.calls == count);
            cases++;
        }
    }
    for (unsigned int cycle = 0; cycle < 1000; cycle++) {
        reset(&m, &state);
        for (unsigned int i = 0; i < ARRAY_SIZE(parent_registers); i++) {
            const struct parent_register *r = &parent_registers[i];
            *address(&m, r->region, r->offset) = ((cycle * 2654435761u) ^ r->offset) & 0x7fffffffu;
        }
        assert(parent_power_off(&state, &ops) == 0);
        assert(parent_power_on(&state, &ops) == 0);
        assert(m.clocks == 1 && m.parent == 1 && !m.child && !state.blocked);
        cases++;
    }
    reset(&m, &state);
    assert(parent_power_off(&state, &ops) == 0);
    m.corrupt = true;
    m.corrupt_offset = parent_registers[0].offset;
    assert(parent_power_on(&state, &ops) == -EUCLEAN);
    assert(state.blocked && state.mismatch_valid && state.mismatch_index == 0);
    assert(state.mismatch_expected == state.saved[0]);
    assert(state.mismatch_actual == (state.saved[0] ^ 1));
    unsigned int first_actual = state.mismatch_actual;
    unsigned int first_expected = state.mismatch_expected;
    cases++;
    m.corrupt_offset = parent_registers[1].offset;
    unsigned int repeated_calls = m.calls;
    assert(parent_power_on(&state, &ops) == -EIO && m.calls == repeated_calls);
    assert(state.mismatch_index == 0 && state.mismatch_actual == first_actual);
    assert(state.mismatch_expected == first_expected);
    cases++;
    reset(&m, &state);
    assert(parent_power_off(&state, &ops) == 0);
    state.saved[14] = 0x80620402u;
    state.saved[15] = 0x80620402u;
    m.pll_stable = true;
    assert(parent_power_on(&state, &ops) == 0);
    assert(!state.blocked && !state.mismatch_valid && m.waits == 2);
    assert(m.cmu[0x14c / 4] == 0xa0620402u);
    assert(m.cmu[0x18c / 4] == 0xa0620402u);
    cases++;
    reset(&m, &state);
    assert(parent_power_off(&state, &ops) == 0);
    state.saved[14] = 0x80620402u;
    m.pll_timeout = true;
    assert(parent_power_on(&state, &ops) == -ETIMEDOUT);
    assert(state.blocked && !state.mismatch_valid && !state.on_count);
    cases++;
    reset(&m, &state);
    assert(parent_power_off(&state, &ops) == 0);
    state.saved[14] = 0x80620402u;
    m.pll_stable = m.corrupt = true;
    m.corrupt_offset = 0x14c;
    assert(parent_power_on(&state, &ops) == -EUCLEAN);
    assert(state.blocked && state.mismatch_valid && state.mismatch_index == 14);
    cases++;
    printf("Parent sequence: %u cases pass. Hardware access is disabled.\n", cases);
    return 0;
}
