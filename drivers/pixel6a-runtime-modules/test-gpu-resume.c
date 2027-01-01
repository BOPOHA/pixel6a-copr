/* SPDX-License-Identifier: MIT */
/* Simulate a logical-on genpd state after failed physical resume. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <errno.h>
#include <stdio.h>
typedef uint32_t u32;
struct embedded_state { bool blocked; int last_error; };
struct parent_state { bool blocked, clocks_active; int last_error; };
struct embedded_ops { int (*pmu_read)(void *, unsigned int, u32 *); void *data; };
#include "gpu-resume-check.h"
struct mock { u32 parent, child; unsigned int reads, fail, gpu_access; };
static int read_pmu(void *data, unsigned int offset, u32 *value)
{
    struct mock *m = data;
    m->reads++;
    if (m->reads == m->fail) return -EIO;
    assert(offset == 0x1e04 || offset == 0x2004);
    *value = offset == 0x1e04 ? m->parent : m->child;
    return 0;
}
int main(void)
{
    const int faults[] = {-EIO, -ETIMEDOUT, -EUCLEAN};
    unsigned int cases = 0;
    for (unsigned int test = 0; test < 13; test++) {
        struct mock m = {.parent=1,.child=1};
        struct embedded_state child = {0};
        struct parent_state parent = {.clocks_active=true};
        struct embedded_ops ops = {read_pmu,&m};
        bool ready = true;
        int expected = 0;
        switch (test) {
        case 0: break;
        case 1: ready=false; expected=-ENODEV; break;
        case 2: parent.clocks_active=false; expected=-EHOSTDOWN; break;
        case 3: m.parent=0; expected=-EHOSTDOWN; break;
        case 4: m.child=0; expected=-EHOSTDOWN; break;
        case 5: m.fail=1; expected=-EIO; break;
        case 6: m.fail=2; expected=-EIO; break;
        default:
            if (test < 10) { parent.blocked=true; parent.last_error=faults[test-7]; }
            else { child.blocked=true; child.last_error=faults[test-10]; }
            expected=faults[(test-7)%3];
        }
        /* The core can report logical-on despite the failed callback. */
        bool logical_on = true;
        int ret = logical_on ? gpu_resume_ready(ready,&child,&parent,&ops) : -EIO;
        if (!ret) m.gpu_access++;
        assert(ret == expected);
        assert(m.gpu_access == (expected == 0));
        if (parent.blocked || child.blocked || !ready || !parent.clocks_active)
            assert(m.reads == 0);
        assert(m.reads <= 2);
        if (parent.blocked || child.blocked) {
            unsigned int reads = m.reads;
            assert(gpu_resume_ready(ready,&child,&parent,&ops) == expected);
            assert(m.reads == reads);
        }
        cases++;
    }
    printf("GPU consumer guard: %u failure and recovery checks pass.\n",cases);
    return 0;
}
