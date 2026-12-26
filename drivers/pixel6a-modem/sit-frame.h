/* SPDX-License-Identifier: GPL-2.0-only */
/* Encode and check one Exynos SIT frame. Do not access hardware. */
#ifndef PIXEL6A_SIT_FRAME_H
#define PIXEL6A_SIT_FRAME_H
#ifdef __KERNEL__
#include <linux/errno.h>
#include <linux/string.h>
#include <linux/types.h>
typedef u8 sit_u8;
typedef u16 sit_u16;
#else
#include <errno.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
typedef uint8_t sit_u8;
typedef uint16_t sit_u16;
#endif

struct sit_frame {
	sit_u16 sequence;
	sit_u8 channel;
	sit_u8 channel_sequence;
	size_t payload_length;
	size_t total_length;
};

static inline sit_u16 sit_get_u16(const sit_u8 *data)
{
	return data[0] | ((sit_u16)data[1] << 8);
}

static inline void sit_put_u16(sit_u8 *data, sit_u16 value)
{
	data[0] = value & 0xff;
	data[1] = value >> 8;
}

static inline int sit_decode(const sit_u8 *data, size_t available,
			     struct sit_frame *frame)
{
	size_t length, total;

	if (!data || !frame)
		return -EINVAL;
	if (available < 12)
		return -EMSGSIZE;
	if (sit_get_u16(data) != 0xabcd)
		return -EPROTO;
	length = sit_get_u16(data + 6);
	if (length < 12)
		return -EPROTO;
	total = (length + 7) & ~(size_t)7;
	if (total > available)
		return -EMSGSIZE;
	/* Fragment reassembly requires the modem channel state machine. */
	if ((sit_get_u16(data + 4) & 0xc000) != 0xc000)
		return -EOPNOTSUPP;
	frame->sequence = sit_get_u16(data + 2);
	frame->channel = data[8];
	frame->channel_sequence = data[9];
	frame->payload_length = length - 12;
	frame->total_length = total;
	return 0;
}

static inline int sit_encode(sit_u8 *data, size_t capacity,
			     const sit_u8 *payload, size_t payload_length,
			     unsigned int channel, sit_u16 sequence,
			     sit_u8 channel_sequence, size_t *total_length)
{
	size_t length, total;

	if (!data || !total_length || (payload_length && !payload) || channel > 255)
		return -EINVAL;
	if (payload_length > 65535 - 12)
		return -EMSGSIZE;
	length = payload_length + 12;
	total = (length + 7) & ~(size_t)7;
	if (total > capacity)
		return -EMSGSIZE;
	if (payload_length)
		memmove(data + 12, payload, payload_length);
	memset(data, 0, 12);
	memset(data + length, 0, total - length);
	sit_put_u16(data, 0xabcd);
	sit_put_u16(data + 2, sequence);
	sit_put_u16(data + 4, 0xc000);
	sit_put_u16(data + 6, length);
	data[8] = channel;
	data[9] = channel_sequence;
	*total_length = total;
	return 0;
}
#endif
