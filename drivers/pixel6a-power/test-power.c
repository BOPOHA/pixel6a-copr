// SPDX-License-Identifier: MIT

#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#define READ_ONCE(value) (value)
#define WRITE_ONCE(target,value) ((target)=(value))
#define __iomem
#define BIT(n) (1U<<(n))
#define ARRAY_SIZE(a) (sizeof(a)/sizeof((a)[0]))
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32;
struct arm_smccc_res { unsigned long a0; };
struct generic_pm_domain { int unused; };
struct clk_bulk_data { int unused; };
struct regmap { int unused; } map;
struct saved_register { u8 region; u16 offset; u32 mask; };
#include DOMAIN_SAVE_HEADER
static struct regmap *pmu=&map;
static struct clk_bulk_data clocks[EXPECTED_CLOCKS];
static bool clocks_active,context_match,allow_off;
static u32 bank[2][4096],saved[ARRAY_SIZE(registers)];
static void *regions[2]={bank[0],bank[1]};
static unsigned int off_count,on_count,status,hardware_on;
static int test_error,clock_refs,secure_calls,power_calls,read_calls,write_calls;
static int fail_clock,fail_read,fail_secure_off,fail_update_off,fail_update_on;
static int fail_poll_off,fail_poll_on;
static int clk_bulk_prepare_enable(int count,struct clk_bulk_data *data)
{ assert(count==EXPECTED_CLOCKS); if(fail_clock)return -EIO; clock_refs++; return 0; }
static void clk_bulk_disable_unprepare(int count,struct clk_bulk_data *data)
{ assert(count==EXPECTED_CLOCKS && clock_refs>0);clock_refs--; }
static void arm_smccc_smc(unsigned long cmd,unsigned long on,unsigned long addr,
 unsigned long group,unsigned long e,unsigned long f,unsigned long g,unsigned long h,
 struct arm_smccc_res *res)
{ assert(cmd==0x82000410 && addr==EXPECTED_SECURE && group==2);secure_calls++;res->a0=(!on && fail_secure_off)?1:0; }
static int regmap_update_bits(struct regmap *m,unsigned int offset,unsigned int mask,unsigned int value)
{ assert(m==pmu && offset==EXPECTED_CONFIG && mask==1);power_calls++;if((!value && fail_update_off)||(value && fail_update_on))return -EIO;hardware_on=!!value;return 0; }
static int regmap_read(struct regmap *m,unsigned int offset,unsigned int *value)
{ assert(offset==EXPECTED_STATUS);if(fail_read)return -EIO;*value=hardware_on;return 0; }
#define regmap_read_poll_timeout(m,o,v,condition,delay,timeout) \
 ({int ret; assert((delay)==50 && (timeout)==20000); (v)=hardware_on; ret=(hardware_on?fail_poll_on:fail_poll_off)?-ETIMEDOUT:0;ret;})
static unsigned int readl(const void *address){read_calls++;return *(const u32*)address;}
static void writel(u32 value,void *address){write_calls++;*(u32*)address=value;}
#define pr_err(...) do {} while(0)
/* ACTUAL_FUNCTIONS */








static void reset(void)
{
 memset(bank,0,sizeof(bank));memset(saved,0,sizeof(saved));
 for(unsigned int i=0;i<ARRAY_SIZE(registers);i++){
 const struct saved_register *r=&registers[i];bank[r->region][r->offset/4]=0x55000000+i;
 }
 allow_off=true;hardware_on=1;clocks_active=true;clock_refs=1;context_match=false;
 off_count=on_count=secure_calls=power_calls=read_calls=write_calls=0;
 fail_clock=fail_read=fail_secure_off=fail_update_off=fail_update_on=fail_poll_off=fail_poll_on=0;
}
int main(void)
{
 struct generic_pm_domain domain;
 reset();assert(domain_off(&domain)==0 && hardware_on==0 && clock_refs==0 && off_count==1);
 assert(read_calls==EXPECTED_REGISTERS && secure_calls==1);memset(bank,0,sizeof(bank));
 assert(domain_on(&domain)==0 && hardware_on==1 && clock_refs==1 && on_count==1 && context_match);
 assert(write_calls==EXPECTED_REGISTERS);for(unsigned int i=0;i<EXPECTED_REGISTERS;i++)assert(saved[i]==0x55000000+i);
 reset();fail_read=1;assert(domain_off(&domain)==-EIO && !power_calls && !secure_calls);
 reset();hardware_on=0;assert(domain_off(&domain)==-EHOSTDOWN && !power_calls && !secure_calls);
 reset();clocks_active=false;assert(domain_off(&domain)==-EHOSTDOWN && !power_calls && !secure_calls);
 reset();fail_secure_off=1;assert(domain_off(&domain)==-EIO && hardware_on==1 && context_match && !off_count);
 reset();fail_update_off=1;assert(domain_off(&domain)==-EIO && hardware_on==1 && context_match && !off_count);
 reset();fail_poll_off=1;assert(domain_off(&domain)==-ETIMEDOUT && hardware_on==1 && context_match && !off_count);
 reset();assert(domain_off(&domain)==0);fail_clock=1;assert(domain_on(&domain)==-EIO && hardware_on==0 && !on_count);
 reset();assert(domain_off(&domain)==0);fail_update_on=1;assert(domain_on(&domain)==-EIO && !on_count);
 reset();assert(domain_off(&domain)==0);fail_poll_on=1;assert(domain_on(&domain)==-ETIMEDOUT && !on_count);
 assert(test_error==-ETIMEDOUT);
 reset();allow_off=false;assert(domain_off(&domain)==-EBUSY && !power_calls && !secure_calls && !read_calls);
 puts(DOMAIN_NAME ": 11 callback and error-path cases pass.");
}
