/* SPDX-License-Identifier: MIT */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/types.h>

#define AOC_UP 0
#define AOC_STATE_ONLINE 1
struct device { struct device *parent; void *data; };
struct aoc_service_dev { struct device dev; bool dead; int service_index, read_queue; };
struct aoc_prvdata { int aoc_process_active; unsigned long read_blocked_mask[1]; void *ipc_base; };
typedef struct { int unused; } aoc_service;
static int aoc_state, slots, message_size, reads, warnings;
static bool valid, readable, ring, read_ok;
static long wait_result;
static int state_after_wait;
static aoc_service service;
static void *dev_get_drvdata(struct device *dev) { return dev ? dev->data : NULL; }
static void atomic_inc(int *value) { (*value)++; }
static void atomic_dec(int *value) { assert(*value > 0); (*value)--; }
static aoc_service *service_at_index(struct aoc_prvdata *data, int index) { return &service; }
static bool aoc_is_valid_dram_address(struct aoc_prvdata *data, aoc_service *s) { return valid; }
static int aoc_service_message_slots(aoc_service *s, int direction) { return slots; }
static bool aoc_service_can_read_message(aoc_service *s, int direction) { return readable; }
static void set_bit(int bit, unsigned long *mask) { *mask |= 1UL << bit; }
static void clear_bit(int bit, unsigned long *mask) { *mask &= ~(1UL << bit); }
static long wait_for_message(long timeout) { assert(timeout > 0); aoc_state = state_after_wait; return wait_result; }
#define wait_event_interruptible_timeout(queue, condition, timeout) wait_for_message(timeout)
#define WARN_ONCE(condition, ...) do { warnings++; } while (0)
static bool aoc_service_is_ring(aoc_service *s) { return ring; }
static size_t aoc_service_current_message_size(aoc_service *s, void *base, int direction) { return message_size; }
static bool aoc_service_read_message(aoc_service *s, void *base, int direction, void *buffer, size_t *size)
{
	reads++;
	if (!read_ok) return false;
	size_t copied = *size < (size_t)message_size ? *size : (size_t)message_size;
	memset(buffer, 0x42, copied);
	*size = copied;
	return true;
}

#include "read-timeout-function.h"

enum test_case { SUCCESS, NULL_DEVICE, NULL_BUFFER, ZERO_SIZE, DEAD,
	NO_PARENT_DATA, OFFLINE, BAD_DRAM, NO_SLOTS, WAIT_TIMEOUT, WAIT_ERROR,
	WAIT_OFFLINE, WAIT_SUCCESS, TOO_LARGE, RING_PARTIAL, READ_FAILED, CASE_COUNT };

int main(void)
{
	for (enum test_case test = SUCCESS; test < CASE_COUNT; test++) {
		struct aoc_prvdata data = { .ipc_base = &service };
		struct device parent = { .data = &data };
		struct aoc_service_dev dev = { .dev.parent = &parent };
		uint8_t buffer[16] = { 0 };
		struct aoc_service_dev *argument = &dev;
		uint8_t *output = buffer;
		size_t size = sizeof(buffer);
		ssize_t expected = 12;
		aoc_state = state_after_wait = AOC_STATE_ONLINE;
		slots = 1; message_size = 12; reads = warnings = 0;
		valid = readable = read_ok = true; ring = false; wait_result = 1;
		switch (test) {
		case SUCCESS: break;
		case NULL_DEVICE: argument = NULL; expected = -EINVAL; break;
		case NULL_BUFFER: output = NULL; expected = -EINVAL; break;
		case ZERO_SIZE: size = 0; expected = -EINVAL; break;
		case DEAD: dev.dead = true; expected = -ENODEV; break;
		case NO_PARENT_DATA: parent.data = NULL; expected = -ENODEV; break;
		case OFFLINE: aoc_state = 0; expected = -EBUSY; break;
		case BAD_DRAM: valid = false; expected = -ENODEV; break;
		case NO_SLOTS: slots = 0; expected = -EBADF; break;
		case WAIT_TIMEOUT: readable = false; wait_result = 0; expected = -ETIMEDOUT; break;
		case WAIT_ERROR: readable = false; wait_result = -EINTR; expected = -EINTR; break;
		case WAIT_OFFLINE: readable = false; state_after_wait = 0; expected = -ENODEV; break;
		case WAIT_SUCCESS: readable = false; break;
		case TOO_LARGE: message_size = 17; expected = -EFBIG; break;
		case RING_PARTIAL: ring = true; message_size = 17; expected = sizeof(buffer); break;
		case READ_FAILED: read_ok = false; expected = -EAGAIN; break;
		case CASE_COUNT: assert(false);
		}
		ssize_t result = aoc_service_read_timeout(argument, output, size, 1000);
		assert(result == expected);
		assert(data.aoc_process_active == 0 && data.read_blocked_mask[0] == 0);
		if (result < 0) assert(buffer[0] == 0);
		else assert(buffer[0] == 0x42 && reads == 1);
		if (test == READ_FAILED) assert(reads == 1);
	}
	printf("%u actual transport-wrapper cases pass.\n", CASE_COUNT);
}
