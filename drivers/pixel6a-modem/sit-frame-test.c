// SPDX-License-Identifier: GPL-2.0-only
/* Check fixed protocol vectors, invalid frames, and buffer limits. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include "sit-frame.h"

int main(void)
{
	const sit_u8 vector[] = {
		0xcd, 0xab, 0x34, 0x12, 0x00, 0xc0, 0x0f, 0x00,
		0x22, 0x09, 0x00, 0x00, 0xaa, 0xbb, 0xcc, 0x00
	};
	const sit_u8 payload[] = { 0xaa, 0xbb, 0xcc };
	sit_u8 data[32], *large = malloc(65536), *large_payload = malloc(65523);
	struct sit_frame frame;
	size_t total, index;

	assert(large && large_payload);
	assert(!sit_decode(vector, sizeof(vector), &frame));
	assert(frame.sequence == 0x1234 && frame.channel == 0x22);
	assert(frame.channel_sequence == 9 && frame.payload_length == 3);
	assert(frame.total_length == 16);
	assert(!sit_encode(data, sizeof(data), payload, 3, 0x22, 0x1234, 9, &total));
	assert(total == sizeof(vector) && !memcmp(data, vector, sizeof(vector)));
	for (index = 0; index < sizeof(vector); index++)
		assert(sit_decode(vector, index, &frame) == -EMSGSIZE);
	memcpy(data, vector, sizeof(vector));
	data[0] = 0;
	assert(sit_decode(data, 16, &frame) == -EPROTO);
	memcpy(data, vector, sizeof(vector));
	data[6] = 11;
	assert(sit_decode(data, 16, &frame) == -EPROTO);
	data[6] = 17;
	assert(sit_decode(data, 16, &frame) == -EMSGSIZE);
	data[6] = 15;
	data[5] = 0x80;
	assert(sit_decode(data, 16, &frame) == -EOPNOTSUPP);
	data[5] = 0x40;
	assert(sit_decode(data, 16, &frame) == -EOPNOTSUPP);
	data[5] = 0;
	assert(sit_decode(data, 16, &frame) == -EOPNOTSUPP);
	assert(sit_decode(NULL, 16, &frame) == -EINVAL);
	assert(sit_decode(vector, 16, NULL) == -EINVAL);
	memset(data, 0x5a, sizeof(data));
	assert(sit_encode(data, 15, payload, 3, 1, 1, 1, &total) == -EMSGSIZE);
	for (index = 0; index < sizeof(data); index++)
		assert(data[index] == 0x5a);
	assert(sit_encode(data, 32, NULL, 1, 1, 1, 1, &total) == -EINVAL);
	assert(sit_encode(NULL, 32, payload, 3, 1, 1, 1, &total) == -EINVAL);
	assert(sit_encode(data, 32, payload, 3, 256, 1, 1, &total) == -EINVAL);
	assert(sit_encode(data, 32, payload, 3, 1, 1, 1, NULL) == -EINVAL);
	assert(sit_encode(data, 32, payload, 65524, 1, 1, 1, &total) == -EMSGSIZE);
	assert(!sit_encode(data, 32, NULL, 0, 0, 0xffff, 0xff, &total));
	assert(!sit_decode(data, total, &frame));
	assert(total == 16 && frame.payload_length == 0 && frame.sequence == 0xffff);
	memset(large_payload, 0xa5, 65523);
	assert(!sit_encode(large, 65536, large_payload, 65523, 255, 0, 0, &total));
	assert(total == 65536 && large[6] == 0xff && large[7] == 0xff);
	assert(large[65534] == 0xa5 && large[65535] == 0);
	assert(!sit_decode(large, total, &frame));
	assert(frame.payload_length == 65523 && frame.total_length == 65536);
	assert(sit_decode(large, 65535, &frame) == -EMSGSIZE);
	memcpy(data, payload, sizeof(payload));
	assert(!sit_encode(data, 32, data, sizeof(payload), 0x22, 0x1234, 9, &total));
	assert(!memcmp(data, vector, sizeof(vector)));
	free(large_payload);
	free(large);
	puts("SIT frame vectors and buffer limit checks pass.");
	return 0;
}
