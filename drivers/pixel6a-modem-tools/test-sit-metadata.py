#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check the actual SIT receive metadata helper."""
import pathlib
import subprocess
import tempfile

source = pathlib.Path("src/plugins/samsung-sit/mm-port-serial-sit.c").read_text()
start = source.index("static void\ntrace_receive_metadata (")
end = source.index("static void\nlog_message (", start)
helper = source[start:end]
prefix = r'''
#include <assert.h>
#include <inttypes.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
typedef uint64_t guint64;
typedef unsigned int guint;
typedef char gchar;
typedef struct { int unused; } MMPortSerialSit;
typedef struct {
    unsigned int type, id, token;
    const void *payload;
} MMSitMessage;
#define G_GUINT64_FORMAT PRIu64
#define G_GUINT64_CONSTANT(value) UINT64_C(value)
#define g_getenv getenv
static char output[256];
static int log_count, clock_count, clock_failure;
static int g_strcmp0(const char *a, const char *b) {
    return a && b ? strcmp(a, b) : a == b ? 0 : a ? 1 : -1;
}
static bool g_str_has_prefix(const char *text, const char *prefix) {
    return strncmp(text, prefix, strlen(prefix)) == 0;
}
static int fake_clock_gettime(clockid_t clock_id, struct timespec *value) {
    assert(clock_id == CLOCK_BOOTTIME);
    clock_count++;
    if (clock_failure)
        return -1;
    value->tv_sec = 3;
    value->tv_nsec = 500000000;
    return 0;
}
#define clock_gettime fake_clock_gettime
static void mm_obj_msg(MMPortSerialSit *self, const char *format, ...) {
    va_list args;
    (void)self;
    va_start(args, format);
    vsnprintf(output, sizeof(output), format, args);
    va_end(args);
    log_count++;
}
'''
checks = r'''
int main(void) {
    MMPortSerialSit port = {0};
    MMSitMessage message = {1, 0x0900, 3, (const void *)(uintptr_t)1};
    unsetenv("MM_SIT_TRACE_METADATA");
    trace_receive_metadata(&port, "<-- response", &message);
    assert(log_count == 0 && clock_count == 0);
    setenv("MM_SIT_TRACE_METADATA", "0", 1);
    trace_receive_metadata(&port, "<-- response", &message);
    assert(log_count == 0 && clock_count == 0);
    setenv("MM_SIT_TRACE_METADATA", "1", 1);
    trace_receive_metadata(&port, "--> request", &message);
    assert(log_count == 0 && clock_count == 0);
    trace_receive_metadata(&port, "<-- response", &message);
    assert(log_count == 1 && clock_count == 1);
    assert(strcmp(output, "SIT receive metadata: boottime_ns=3500000000 type=1 id=0x0900 token=0x0003") == 0);
    message.type = 2;
    message.id = 0x0901;
    message.token = 4;
    trace_receive_metadata(&port, "<-- indication", &message);
    assert(log_count == 2 && clock_count == 2);
    assert(strcmp(output, "SIT receive metadata: boottime_ns=3500000000 type=2 id=0x0901 token=0x0004") == 0);
    trace_receive_metadata(&port, "<-- late response", &message);
    assert(log_count == 3 && clock_count == 3);
    clock_failure = 1;
    trace_receive_metadata(&port, "<-- response", &message);
    assert(log_count == 3 && clock_count == 4);
    puts("SIT metadata checks passed.");
    return 0;
}
'''
with tempfile.TemporaryDirectory() as directory:
    program = pathlib.Path(directory) / "metadata.c"
    binary = pathlib.Path(directory) / "metadata"
    program.write_text(prefix + helper + checks)
    subprocess.run(["cc", "-std=c11", "-D_POSIX_C_SOURCE=200809L", "-Wall",
                    "-Wextra", "-Werror", str(program), "-o", str(binary)], check=True)
    subprocess.run([str(binary)], check=True)
