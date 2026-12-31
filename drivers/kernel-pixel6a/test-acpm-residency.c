/* SPDX-License-Identifier: GPL-2.0-only */
#include <assert.h>
#include <stdio.h>
#include "acpm-residency-format.h"

static unsigned char memory[8192];
static unsigned int reads, unstable, failed, payload_reads;
static unsigned int tests;
static unsigned int flex_check;

static void put32(unsigned int offset, u32 value)
{
	unsigned int i;
	for (i = 0; i < 4; i++) memory[offset+i] = value >> (i*8);
}
static int read_memory(void *context, u32 offset, void *data, size_t length)
{
	(void)context;
	reads++;
	if (flex_check && offset >= 4096) {
		assert(length==4);
		assert(offset==4096+360 || offset==4096+364 || offset==4096+380 || offset==4096+172);
	}
	if (failed) return -EIO;
	if (offset >= 2048) payload_reads++;
	if (flex_check && offset >= 4096) {
		assert(length==4);
		assert(offset==4096+360 || offset==4096+364 || offset==4096+380 || offset==4096+172);
	}
	memcpy(data, memory+offset, length);
	if (unstable==4 && offset>=2048) put32(772,2304);
	if ((unstable==1 && (reads & 1)) ||
	    (unstable==2 && offset>=2048 && (payload_reads & 1)) ||
	    (unstable==3 && offset>=2048 && (((payload_reads-1)/4)&1))) ((unsigned char *)data)[0] ^= 1;
	return 0;
}
static struct acpm_res_reader reader = {read_memory, NULL, sizeof(memory)};
static void reset(void)
{
	memset(memory, 0, sizeof(memory));
	reads = unstable = failed = payload_reads = 0;
	reader.size = sizeof(memory);
	put32(128, 256); put32(132, 1); put32(256+12, 512);
	memory[512+64] = 1; put32(512+68, 768);
	put32(768, 352); put32(772, 2048);
	memcpy(memory+780, "CORE_STATS", 11);
}
static void expect(int code)
{
	struct acpm_res_buffer result[3];
	assert(acpm_res_find(&reader, 128, result) == code);
	assert(payload_reads == 0);
	tests++;
}
int main(void)
{
	unsigned char data[688];
	struct acpm_res_buffer result[3];
	unsigned int i;
	reset(); expect(0);
	assert(!acpm_res_find(&reader,128,result));
	assert(result[0].offset==2048 && result[0].size==352);
	assert(!result[1].size && !result[2].size);
	assert(!acpm_res_snapshot(&reader,128,0,data)); tests++;
	reset(); assert(acpm_res_snapshot(&reader,128,1,data)==-ENOENT); tests++;
	reset(); assert(acpm_res_snapshot(&reader,128,3,data)==-EINVAL); tests++;
	reset(); put32(132,0); expect(0);
	reset(); put32(132,33); expect(-EINVAL);
	reset(); put32(128,0); expect(-EINVAL);
	reset(); put32(128,257); expect(-EINVAL);
	reset(); put32(128,0xfffffff0); expect(-EINVAL);
	reset(); reader.size=134; expect(-EINVAL);
	reset(); put32(268,0); expect(0);
	reset(); put32(268,513); expect(-EINVAL);
	reset(); put32(268,8192-64); expect(-EINVAL);
	reset(); memory[575]=1; expect(0);
	reset(); memory[576]=0; expect(0);
	reset(); memory[576]=2; expect(-EPROTONOSUPPORT);
	reset(); put32(580,0); expect(0);
	reset(); put32(580,769); expect(-EINVAL);
	reset(); put32(580,8192-20); expect(-EINVAL);
	reset(); memset(memory+780,'x',12); expect(-EINVAL);
	reset(); put32(768,351); expect(-EINVAL);
	reset(); put32(768,353); expect(-EINVAL);
	reset(); put32(768,704); memset(memory+780,0,12); memcpy(memory+780,"SOC_STATS",10); expect(-EINVAL);
	reset(); put32(768,4097); expect(-EINVAL);
	reset(); put32(772,0); expect(-EINVAL);
	reset(); put32(772,2049); expect(-EINVAL);
	reset(); put32(772,8192-340); expect(-EINVAL);
	reset(); put32(776,768); expect(-ELOOP);
	reset(); put32(776,800); memcpy(memory+800,memory+768,24);
	put32(808,0); expect(-EINVAL);
	reset(); put32(776,800); memset(memory+800,0,24);
	memcpy(memory+812,"OTHER",6); put32(804,0xffffffff); expect(0);
	reset(); put32(776,800); put32(800,656); put32(804,3072);
	memcpy(memory+812,"SOC_STATS",10);
	put32(808,832); put32(832,688); put32(836,4096);
	memcpy(memory+844,"FLEXPMU_DBG",12); expect(0);
	flex_check=1;
	assert(!acpm_res_snapshot(&reader,128,2,data)); tests++;
	flex_check=0;
	reset(); put32(132,2); memcpy(memory+304,memory+256,48); expect(-ELOOP);
	reset(); unstable=1; expect(-EAGAIN); assert(reads==10);
	reset(); failed=1; expect(-EIO); assert(reads==1);
	reset(); unstable=2;
	assert(acpm_res_snapshot(&reader,128,0,data)==-EAGAIN);
	assert(payload_reads==10); tests++;
	reset(); unstable=4;
	assert(acpm_res_snapshot(&reader,128,0,data)==-EAGAIN); tests++;
	reset(); put32(768,384); put32(772,4096);
	memset(memory+780,0,12); memcpy(memory+780,"FLEXPMU_DBG",12);
	unstable=3; flex_check=1;
	assert(acpm_res_snapshot(&reader,128,2,data)==-EAGAIN);
	assert(payload_reads==40); flex_check=0; tests++;
	reset(); put32(580,768);
	for (i=0; i<65; i++) {
		u32 at=768+i*24;
		memset(memory+at,0,24); memcpy(memory+at+12,"OTHER",6);
		put32(at+8,i==64 ? 0 : at+24);
	}
	/* The test reader marks this metadata range separately. */
	reader.size=2300;
	assert(acpm_res_find(&reader,128,result)==-EINVAL); tests++;
	reset();
	{
		unsigned char baseline[sizeof(memory)];
		u32 seed=0x5a101;
		memcpy(baseline,memory,sizeof(memory));
		for (i=0; i<50000; i++) {
			u32 at;
			memcpy(memory,baseline,sizeof(memory));
			seed=seed*1664525u+1013904223u; at=seed%sizeof(memory);
			memory[at]^=(unsigned char)(seed>>24);
			seed=seed*1664525u+1013904223u;
			reader.size=seed%(sizeof(memory)+1);
			(void)acpm_res_find(&reader,128,result);
		}
	}
	printf("%u metadata and snapshot cases and 50000 bounds cases passed.\n",tests);
	return 0;
}
