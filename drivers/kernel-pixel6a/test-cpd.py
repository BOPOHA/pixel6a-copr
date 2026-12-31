#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check the actual CPD state, eligibility, and PMU sequences."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile

root = Path(sys.argv[1])
source = root / 'drivers/soc/samsung'
register_source = (root / 'include/linux/soc/samsung/exynos-regs-pmu.h').read_text()
register_names = ('GS101_CPU_INFORM', 'GS101_GRP1_INTR_BID_UPEND',
                  'GS101_GRP1_INTR_BID_CLEAR', 'GS101_GRP2_INTR_BID_ENABLE',
                  'GS101_GRP2_INTR_BID_UPEND', 'GS101_GRP2_INTR_BID_CLEAR')
registers = []
for name in register_names:
    match = re.search(r'^#define[ \t]+' + name + r'(?:\([^\n]*?\))?[ \t]+[^\n]+$', register_source, re.M)
    assert match, name
    registers.append(match.group(0))
programs = {
    'control': r'''
/* SPDX-License-Identifier: GPL-2.0-only */
/* Test the actual CPD state machine without hardware. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define BIT(n) (1UL << (n))
typedef uint64_t u64;
#include "gs101-cpd-control.h"

struct mock {
	unsigned int offline, online, hint, cpu, value;
	int offline_error, online_error, hint_error;
};
static int offline(void *data, unsigned int cpu)
{
	struct mock *m = data;
	m->offline++; m->cpu = cpu;
	return m->offline_error;
}
static int online(void *data, unsigned int cpu)
{
	struct mock *m = data;
	m->online++; m->cpu = cpu;
	return m->online_error;
}
static int hint(void *data, unsigned int cpu, unsigned int value)
{
	struct mock *m = data;
	m->hint++; m->cpu = cpu; m->value = value;
	return m->hint_error;
}

int main(void)
{
	unsigned int cpu, first, round, cases = 0;
	struct gs101_cpd_control state;
	struct mock m;
	struct gs101_cpd_ops ops = {offline, online, hint, &m};
	for (cpu = 0; cpu < 8; cpu++) {
		memset(&state, 0, sizeof(state)); memset(&m, 0, sizeof(m));
		assert(gs101_cpd_start(&state, &ops, cpu) == 0);
		assert(gs101_cpd_start(&state, &ops, cpu) == -EALREADY);
		assert(gs101_cpd_request(&state, &ops, cpu, false) == 0);
		assert(gs101_cpd_request(&state, &ops, cpu, true) == 0);
		assert(m.hint == (cpu >= 4));
		assert(gs101_cpd_finish(&state, &ops, cpu, false) == 0);
		assert(gs101_cpd_finish(&state, &ops, cpu, false) == 0);
		assert(!state.prepared && !state.active && m.online == 1);
		cases++;
	}
	for (first = 4; first < 8; first += 2) {
		for (round = 0; round < 2; round++) {
			unsigned int exit_cpu = first + round;
			unsigned int other = first + (round ^ 1);
			unsigned int cluster = (first - 4) / 2;
			memset(&state, 0, sizeof(state)); memset(&m, 0, sizeof(m));
			assert(!gs101_cpd_start(&state, &ops, first));
			assert(!gs101_cpd_start(&state, &ops, first + 1));
			assert(!gs101_cpd_request(&state, &ops, first + 1, true));
			assert(!gs101_cpd_request(&state, &ops, first, true));
			assert(m.hint == 1 && m.value == 2 && state.requests[cluster] == 1);
			assert(!gs101_cpd_finish(&state, &ops, exit_cpu, false));
			assert(state.exits[cluster] == 1 && !state.active);
			assert(!gs101_cpd_finish(&state, &ops, other, true));
			assert(state.exits[cluster] == 1 && !state.cancelled[cluster]);
			cases++;
		}
	}
	for (cpu = 4; cpu < 8; cpu++) {
		memset(&state, 0, sizeof(state)); memset(&m, 0, sizeof(m));
		m.offline_error = -EIO;
		assert(gs101_cpd_start(&state, &ops, cpu) == -EIO);
		assert(!state.prepared && m.online == 1 && state.failures == 1);
		m.online_error = -EIO;
		assert(gs101_cpd_start(&state, &ops, cpu) == -EIO);
		assert(state.blocked && state.rollback_failures == 1);
		assert(gs101_cpd_start(&state, &ops, cpu) == -EIO);
		cases++;
		memset(&state, 0, sizeof(state)); memset(&m, 0, sizeof(m));
		assert(!gs101_cpd_start(&state, &ops, cpu));
		m.hint_error = -EIO;
		assert(gs101_cpd_request(&state, &ops, cpu, true) == -EIO);
		assert(!state.prepared && !state.active && !state.requests[(cpu - 4) / 2]);
		assert(m.online == 1 && state.failures == 1);
		cases++;
		memset(&state, 0, sizeof(state)); memset(&m, 0, sizeof(m));
		assert(!gs101_cpd_start(&state, &ops, cpu));
		assert(!gs101_cpd_request(&state, &ops, cpu, true));
		m.online_error = -EIO;
		assert(gs101_cpd_finish(&state, &ops, cpu, true) == -EIO);
		assert(!state.active && !state.prepared && state.blocked);
		assert(state.cancelled[(cpu - 4) / 2] == 1);
		cases++;
		memset(&state, 0, sizeof(state)); memset(&m, 0, sizeof(m));
		gs101_cpd_hotplug(&state, cpu);
		assert(!state.blocked);
		assert(!gs101_cpd_start(&state, &ops, cpu));
		gs101_cpd_hotplug(&state, cpu);
		assert(state.blocked && state.failures == 1);
		cases++;
	}
	memset(&state, 0, sizeof(state)); memset(&m, 0, sizeof(m));
	assert(gs101_cpd_start(&state, &ops, 8) == -EINVAL);
	assert(gs101_cpd_request(&state, &ops, 4, true) == -EINVAL);
	assert(!gs101_cpd_finish(&state, &ops, 8, false));
	assert(!m.offline && !m.online && !m.hint); cases++;
	printf("%u actual CPD control cases pass.\n", cases);
	return 0;
}
''',
    'hardware': r'''
/* SPDX-License-Identifier: GPL-2.0-only */
/* Test the actual PMU sequence with regmap errors. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define BIT(n) (1UL << (n))
typedef uint32_t u32;
typedef uint64_t u64;
#include "gs101-cpd-control.h"
#include "test-registers.h"
struct regmap { unsigned int id; };
struct context { struct regmap *pmureg, *pmuintrgen; };
static struct regmap maps[2] = {{0}, {1}};
static struct context context = {&maps[0], &maps[1]};
static struct context *pmu_context = &context;
struct call { unsigned int map, kind, reg, mask, value; };
static struct call calls[20];
static unsigned int count, fail_at, current_cpu;
static unsigned int smp_processor_id(void) { return current_cpu; }
static int record(struct regmap *map, unsigned int kind, unsigned int reg,
                  unsigned int mask, unsigned int value)
{
    assert(count < 20);
    calls[count++] = (struct call){map->id, kind, reg, mask, value};
    return count == fail_at ? -EIO : 0;
}
static int regmap_write(struct regmap *map, unsigned int reg, unsigned int value)
{ return record(map, 0, reg, 0, value); }
static int regmap_update_bits(struct regmap *map, unsigned int reg,
                              unsigned int mask, unsigned int value)
{ return record(map, 1, reg, mask, value); }
static int regmap_read(struct regmap *map, unsigned int reg, unsigned int *value)
{ *value = 0xffff; return record(map, 2, reg, 0, 0); }
#include "gs101-cpd-hardware.h"
static void reset(unsigned int failure)
{ count = 0; fail_at = failure; memset(calls, 0, sizeof(calls)); }
int main(void)
{
    unsigned int cpu, failure, cases = 0;
    for (cpu = 0; cpu < 8; cpu++) {
        current_cpu = cpu; reset(0);
        assert(!gs101_cpd_hardware.offline(NULL, cpu) && count == 6);
        assert(calls[0].map == 0 && calls[0].reg == GS101_CPU_INFORM(cpu));
        assert(calls[0].value == 1);
        assert(calls[1].reg == GS101_GRP2_INTR_BID_ENABLE);
        assert(calls[1].mask == BIT(cpu) && calls[1].value == BIT(cpu));
        assert(calls[2].reg == GS101_GRP1_INTR_BID_UPEND);
        assert(calls[3].reg == GS101_GRP1_INTR_BID_CLEAR);
        assert(calls[3].value == BIT(cpu));
        assert(calls[4].reg == GS101_GRP1_INTR_BID_UPEND);
        assert(calls[5].reg == GS101_GRP1_INTR_BID_CLEAR);
        assert(calls[5].value == BIT(cpu + 8)); cases++;
        for (failure = 1; failure <= 6; failure++) {
            struct gs101_cpd_control state = {0};
            reset(failure);
            assert(gs101_cpd_hardware.offline(NULL, cpu) == -EIO);
            assert(count == failure); cases++;
            reset(failure);
            assert(gs101_cpd_start(&state, &gs101_cpd_hardware, cpu) == -EIO);
            assert(!state.prepared && !state.blocked);
            assert(count == failure + 4);
            assert(calls[failure].reg == GS101_CPU_INFORM(cpu));
            assert(!calls[failure].value); cases++;
        }
        reset(0);
        assert(!gs101_cpd_hardware.online(NULL, cpu) && count == 4);
        assert(calls[0].reg == GS101_CPU_INFORM(cpu) && !calls[0].value);
        assert(calls[1].reg == GS101_GRP2_INTR_BID_ENABLE);
        assert(calls[1].mask == BIT(cpu) && !calls[1].value);
        assert(calls[2].reg == GS101_GRP2_INTR_BID_UPEND);
        assert(calls[3].reg == GS101_GRP2_INTR_BID_CLEAR);
        assert(calls[3].value == BIT(cpu)); cases++;
        for (failure = 1; failure <= 4; failure++) {
            reset(failure);
            assert(gs101_cpd_hardware.online(NULL, cpu) == -EIO);
            assert(count == (failure == 3 ? 3 : 4)); cases++;
        }
        reset(0);
        assert(!gs101_cpd_hardware.hint(NULL, cpu, 2));
        assert(count == 1 && calls[0].map == 0 && calls[0].value == 2);
        reset(0);
        assert(gs101_cpd_hardware.hint(NULL, cpu, 3) == -EINVAL && !count);
        assert(gs101_cpd_hardware.online(NULL, cpu ^ 1) == -EINVAL && !count);
        assert(gs101_cpd_hardware.offline(NULL, cpu ^ 1) == -EINVAL && !count);
        cases++;
        {
            struct gs101_cpd_control state = {0};
            reset(0);
            gs101_cpd_hotplug(&state, cpu);
            assert(!gs101_cpd_start(&state, &gs101_cpd_hardware, cpu));
            assert(!gs101_cpd_request(&state, &gs101_cpd_hardware, cpu, true));
            assert(!gs101_cpd_finish(&state, &gs101_cpd_hardware, cpu, false));
            assert(!state.prepared && !state.active); cases++;
        }
    }
    reset(0);
    assert(gs101_cpd_hardware.online(NULL, 8) == -EINVAL && !count);
    assert(gs101_cpd_hardware.offline(NULL, 8) == -EINVAL && !count); cases++;
    printf("%u actual PMU sequence cases pass.\n", cases);
    return 0;
}
''',
    'eligibility': r'''
/* SPDX-License-Identifier: MIT */
#include <assert.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef int64_t s64;
typedef uint32_t u32;
#define BIT(n) (1UL << (n))
#include "gs101-cpd-eligibility.h"

static struct gs101_cpd_snapshot ready(void)
{
	struct gs101_cpd_snapshot state = { .online = 255, .idle = 255, .read_mask = 255,
		.now = 1000000000 };
	for (unsigned int i = 0; i < 8; i++)
		state.deadline[i] = state.now + GS101_CPD_TARGET_NS;
	return state;
}

static uint32_t random_state = 137;
static uint32_t random_value(void)
{
	random_state = random_state * 1664525U + 1013904223U;
	return random_state;
}

int main(void)
{
	struct gs101_cpd_snapshot state;
	unsigned int cases = 0;
#define CHECK(cpu, expected) do { assert(gs101_cpd_check(cpu, &state) == expected); cases++; } while (0)
	state = ready();
	for (unsigned int cpu = 0; cpu < 64; cpu++)
		CHECK(cpu, cpu >= 4 && cpu < 8 ? GS101_CPD_READY : GS101_CPD_UNSUPPORTED);
	CHECK(UINT_MAX, GS101_CPD_UNSUPPORTED);
	state.online &= ~BIT(4); CHECK(4, GS101_CPD_OFFLINE);
	state = ready(); state.hotplug = BIT(5); CHECK(4, GS101_CPD_HOTPLUG);
	state = ready(); state.hotplug = BIT(6); CHECK(4, GS101_CPD_READY);
	state = ready(); state.idle &= ~BIT(5); CHECK(4, GS101_CPD_BUSY);
	state = ready(); state.deadline[5]--; CHECK(4, GS101_CPD_SHORT);
	state = ready(); state.deadline[4] = 0; CHECK(4, GS101_CPD_SHORT);
	state = ready(); state.deadline[5] = INT64_MIN; CHECK(4, GS101_CPD_SHORT);
	state = ready(); state.deadline[4] = state.deadline[5] = INT64_MAX; CHECK(4, GS101_CPD_READY);
	state = ready(); state.now = -1; CHECK(4, GS101_CPD_SHORT);
	state = ready(); state.read_errors = BIT(5); CHECK(4, GS101_CPD_READ_ERROR);
	state = ready(); state.read_mask = 0; CHECK(4, GS101_CPD_READ_ERROR);
	state = ready(); state.status[5] = 1; state.hint[5] = 2; CHECK(4, GS101_CPD_PEER_HINT);
	state.hint[5] = 3; CHECK(4, GS101_CPD_PEER_HINT);
	state.status[5] = 0; CHECK(4, GS101_CPD_READY);
	state.status[5] = 1; state.hint[5] = 1; CHECK(4, GS101_CPD_READY);
	state = ready(); state.online &= ~BIT(5); state.idle &= ~BIT(5);
	state.read_errors = state.hotplug = BIT(5); state.deadline[5] = 0;
	CHECK(4, GS101_CPD_READY);

	for (unsigned int trial = 0; trial < 50000; trial++) {
		state = ready();
		state.online = random_value() & 255;
		state.idle = random_value() & 255;
		state.hotplug = random_value() & 255;
		state.read_errors = random_value() & 255;
		state.read_mask = random_value() & 255;
		unsigned int cpu = random_value() & 63;
		for (unsigned int i = 0; i < 8; i++) {
			state.deadline[i] += (int)(random_value() % 20000001) - 10000000;
			state.status[i] = random_value() & 1;
			state.hint[i] = random_value() & 3;
		}
		if (gs101_cpd_check(cpu, &state) == GS101_CPD_READY) {
			assert(cpu >= 4 && cpu < 8 && (state.online & BIT(cpu)));
			unsigned int first = cpu & ~1U;
			for (unsigned int sibling = first; sibling < first + 2; sibling++) {
				if (!(state.online & BIT(sibling))) continue;
				assert(state.idle & BIT(sibling));
				assert(!(state.hotplug & BIT(sibling)));
				assert(state.deadline[sibling] - state.now >= GS101_CPD_TARGET_NS);
				if (sibling == cpu) continue;
				assert(!(state.read_errors & BIT(sibling)));
				assert(state.read_mask & BIT(sibling));
				assert(!state.status[sibling] || state.hint[sibling] < 2);
			}
		}
	}
	printf("%u boundary cases and 50000 snapshot cases pass.\n", cases);
}
''',
}

with tempfile.TemporaryDirectory(prefix='pixel6a-cpd-check-') as directory:
    work = Path(directory)
    (work / 'test-registers.h').write_text('\n'.join(registers) + '\n')
    for name, program in programs.items():
        file = work / (name + '.c')
        binary = work / name
        file.write_text(program)
        subprocess.run(['clang', '-std=c11', '-Wall', '-Wextra', '-Werror',
                        '-Wno-unused-parameter', '-I', str(source), '-I', str(work),
                        str(file), '-o', str(binary)], check=True)
        subprocess.run([str(binary)], check=True)
