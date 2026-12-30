#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check the actual restore function before a device power test."""
from pathlib import Path
import subprocess
import tempfile
source=Path(__file__).with_name('pixel6a_csis_node.c').read_text()
start=source.index('static int restore_power(void)')
end=source.index('\nstatic void release_inputs',start)
function=source[start:end]
header=Path(__file__).with_name('csis-save.h').read_text()
code=r'''
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
#define __iomem
#define ARRAY_SIZE(a) (sizeof(a)/sizeof((a)[0]))
#define pr_err(...) ((void)0)
struct saved_register {u8 region; u16 offset; u32 mask;};
'''+header+r'''
static unsigned char memory[2][0x4000];
static void *regions[2]={memory[0],memory[1]};
static u32 saved[ARRAY_SIZE(registers)];
static unsigned int after_status, writes, reads;
static int power_error, secure_error, mismatch;
static bool on, secure, context_match;
static int set_power(bool value, unsigned int *state) {
 assert(value); if(power_error) return power_error;
 on=true; *state=1; return 0;
}
static int secure_power(bool value) {
 assert(on && value); if(secure_error) return secure_error;
 secure=true; return 0;
}
static void writel(u32 value, void *address) {
 assert(on && secure); memcpy(address,&value,sizeof(value)); writes++;
}
static u32 readl(void *address) {
 u32 value; assert(on && secure); memcpy(&value,address,sizeof(value));
 if((int)reads==mismatch) value^=1;
 reads++; return value;
}
'''+function+r'''
static void reset(void) {
 unsigned int i; memset(memory,0,sizeof(memory));
 on=secure=context_match=false; power_error=secure_error=0;
 mismatch=-1; writes=reads=after_status=0;
 for(i=0;i<ARRAY_SIZE(saved);i++) saved[i]=0x12345600+i;
}
int main(void) {
 unsigned int i; reset(); assert(restore_power()==0);
 assert(context_match && writes==ARRAY_SIZE(saved) && reads==ARRAY_SIZE(saved));
 reset(); power_error=-ETIMEDOUT;
 assert(restore_power()==-ETIMEDOUT && writes==0 && reads==0);
 reset(); secure_error=-EIO;
 assert(restore_power()==-EIO && writes==0 && reads==0);
 for(i=0;i<ARRAY_SIZE(saved);i++) {
  reset(); mismatch=i; assert(restore_power()==-EUCLEAN);
  assert(!context_match && writes==ARRAY_SIZE(saved) && reads==ARRAY_SIZE(saved));
 }
 puts("59 CSI restore cases pass. No MMIO occurs before power and secure access.");
 return 0;
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-csis-test-') as work:
 p=Path(work); (p/'test.c').write_text(code)
 subprocess.run(['clang','-std=gnu11','-Wall','-Wextra','-Werror',str(p/'test.c'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
