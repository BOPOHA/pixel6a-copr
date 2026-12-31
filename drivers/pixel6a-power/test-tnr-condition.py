from pathlib import Path
import json
import re
import subprocess

base = Path.cwd()
wrapper = (base / 'pixel6a_tnr_power.c').read_text()
shared = (base / 'power-domain.h').read_text()
def function(source, name):
    start = re.search(r'static (?:int|void) ' + name + r'\(', source).start()
    if source[source.index(')', start)+1:].lstrip().startswith(';'):
        start = re.search(r'static int ' + name + r'\(void\)\n\{', source).start()
    opening = source.index('{', start)
    end = opening + 1
    depth = 1
    while depth:
        depth += (source[end] == '{') - (source[end] == '}')
        end += 1
    return source[start:end]
functions = [function(wrapper, name) for name in ('tnr_update_qch', 'tnr_prepare_off')]
functions += [function(shared, name) for name in ('clocks_on', 'clocks_off', 'secure_power', 'set_power', 'save_context', 'restore_power', 'domain_on', 'domain_off')]
defines = '\n'.join(re.findall(r'^#define .*$', wrapper, re.M)) + '\n'
defines += '#define EXPECTED_CLOCKS 1\n#define EXPECTED_REGISTERS 53\n#define EXPECTED_CONFIG 0x2800\n#define EXPECTED_STATUS 0x2804\n#define EXPECTED_SECURE 0x1bc10204\n#define DOMAIN_RESTORE_STEP(index) 0\n'
s = (base / 'test-power.c').read_text()
s = s.replace('struct regmap { int unused; } map;', '''struct regmap { int unused; } map, otp;
struct device_node { int unused; } node;
struct device { int driver; };
struct platform_device { struct device dev; } pdev={{1}};
#define ENODEV 19
#define EPROBE_DEFER 517
static bool condition_checked,condition_matches;
static unsigned int product_id;
static int failure,put_count,bad_read;
static struct device_node *of_find_compatible_node(void *a,void *b,const char *name)
{assert(!strcmp(name,"google,gs101-otp"));return failure==1?NULL:&node;}
static struct platform_device *of_find_device_by_node(struct device_node *n)
{assert(n==&node);return failure==2?NULL:&pdev;}
static void of_node_put(struct device_node *n){assert(n==&node);}
static struct regmap *dev_get_regmap(struct device *dev,void *name)
{assert(dev==&pdev.dev && !name);return failure==4?NULL:&otp;}
static void put_device(struct device *dev){assert(dev==&pdev.dev);put_count++;}
static int tnr_prepare_off(void);''')
s = s.replace('{ assert(offset==EXPECTED_STATUS);if(fail_read)return -EIO;*value=hardware_on;return 0; }',
              '{ if(m==&otp){assert(offset==0);if(failure==5)return -EIO;*value=product_id;return 0;}assert(offset==EXPECTED_STATUS);if(fail_read)return -EIO;*value=hardware_on;return 0; }')
s = s.replace('read_calls++;return *(const u32*)address;', 'read_calls++;return *(const u32*)address ^ (read_calls==bad_read?1U:0U);')
s = s.replace('/* ACTUAL_FUNCTIONS */', '\n'.join(functions)).replace('int main(void)', 'static void base_cases(void)')
s += '''
static void reset_condition(void)
{
 reset();failure=put_count=bad_read=0;product_id=0;pdev.dev.driver=1;
 condition_checked=condition_matches=false;
 bank[0][0x30e4/4]=0x12345678;bank[0][0x30e8/4]=0x87654321;
}
int main(void)
{
 reset_condition();base_cases();
 reset_condition();assert(tnr_prepare_off()==0 && condition_checked && !condition_matches && !write_calls && put_count==1);
 reset_condition();product_id=0x09845000;assert(tnr_prepare_off()==0 && condition_matches && write_calls==2);
 assert(bank[0][0x30e4/4]==0x1234567c && bank[0][0x30e8/4]==0x87654324);
 reset_condition();product_id=0x09845001;assert(tnr_prepare_off()==0 && !condition_matches && !write_calls);
 for(int f=1;f<=5;f++){
  reset_condition();failure=f;if(f==3)pdev.dev.driver=0;
  assert(tnr_prepare_off()<0 && !condition_checked && !write_calls);
  assert(put_count==(f>=3));
 }
 reset_condition();product_id=0x09845000;bad_read=2;assert(tnr_prepare_off()==-EIO && write_calls==1);
 reset_condition();product_id=0x09845000;bad_read=4;assert(tnr_prepare_off()==-EIO && write_calls==2);
 reset_condition();failure=5;assert(domain_off(NULL)==-EIO && hardware_on==1 && context_match && off_count==0);
 reset_condition();product_id=0x09845000;bad_read=EXPECTED_REGISTERS+2;
 assert(domain_off(NULL)==-EIO && hardware_on==1 && context_match && off_count==0);
 assert(bank[0][0x30e4/4]==0x12345678 && bank[0][0x30e8/4]==0x87654321);
 puts("tnr: condition, ownership failures, and partial-write restoration pass.");
 return 0;
}
'''
p = base / 'tnr-condition-test.c'
p.write_text(defines + s)
subprocess.run(['clang', '-std=gnu11', '-Wall', '-Wextra', '-Werror', '-Wno-unused-parameter', str(p), '-o', str(base / 'tnr-condition-test')], check=True)
subprocess.run([str(base / 'tnr-condition-test')], check=True)
