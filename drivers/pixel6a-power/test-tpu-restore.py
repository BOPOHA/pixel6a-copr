#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test the actual TPU callbacks and the ordered PLL check."""
from pathlib import Path
import re
import subprocess

base = Path(__file__).resolve().parent
shared = (base / 'power-domain.h').read_text()
wrapper = (base / 'pixel6a_tpu_power.c').read_text()


def function(source, name):
    match = re.search(r'static (?:int|void) ' + name + r'\([^;]*?\)\n\{', source)
    assert match, name
    opening = source.index('{', match.start())
    end = opening + 1
    depth = 1
    while depth:
        depth += (source[end] == '{') - (source[end] == '}')
        end += 1
    return source[match.start():end]


names = ('clocks_on', 'clocks_off', 'secure_power', 'set_power',
         'save_context', 'restore_power', 'domain_on', 'domain_off')
functions = [function(wrapper, 'tpu_restore_step')]
functions += [function(shared, name) for name in names]
defines = '\n'.join(re.findall(r'^#define .*$', wrapper, re.M)) + '\n'
defines += '''#define EXPECTED_CLOCKS 4
#define EXPECTED_REGISTERS 36
#define EXPECTED_CONFIG 0x2900
#define EXPECTED_STATUS 0x2904
#define EXPECTED_SECURE 0x1cc10204
#define DOMAIN_PRE_OFF() 0
'''
source = (base / 'test-power.c').read_text()
source = source.replace('/* ACTUAL_FUNCTIONS */', '''
static unsigned int pll_waits;
#define readl_poll_timeout(address,value,condition,delay,timeout) \\
 ({ assert((address)==regions[0]+0x010c && (delay)==50 && (timeout)==20000); \\
    pll_waits++; (value)=readl(address); (condition)?0:-ETIMEDOUT; })
''' + '\n'.join(functions))
source = source.replace('int main(void)', 'static void base_cases(void)')
source += '''
int main(void)
{
 base_cases();
 reset(); pll_waits=0;
 assert(domain_off(NULL)==0); memset(bank,0,sizeof(bank));
 assert(domain_on(NULL)==0 && !pll_waits && context_match);
 reset(); pll_waits=0; bank[0][0x010c/4] |= BIT(31) | BIT(29);
 assert(domain_off(NULL)==0); memset(bank,0,sizeof(bank));
 assert(domain_on(NULL)==0 && pll_waits==1 && context_match);
 reset(); pll_waits=0; bank[0][0x010c/4] |= BIT(31);
 assert(domain_off(NULL)==0); memset(bank,0,sizeof(bank));
 assert(domain_on(NULL)==-ETIMEDOUT && pll_waits==1 && !on_count);
 assert(write_calls==12 && bank[0][0x0100/4]==0 && !context_match);
 saved[11] |= BIT(29);
 assert(domain_on(NULL)==0 && on_count==1 && context_match && clock_refs==1);
 reset(); pll_waits=0; bank[0][0x010c/4] |= BIT(31) | BIT(29);
 fail_secure_off=1;
 assert(domain_off(NULL)==-EIO && hardware_on && !off_count && context_match);
 assert(pll_waits==1 && clock_refs==1);
 puts("TPU: PLL skip, lock, timeout, retry, and failed-off restoration pass.");
 return 0;
}
'''
output = base / 'test-restore.c'
output.write_text(defines + source)
subprocess.run(['clang', '-std=gnu11', '-Wall', '-Wextra', '-Werror',
                '-Wno-unused-parameter', '-fsanitize=address,undefined',
                str(output), '-o', str(base / 'test-restore')], check=True)
subprocess.run([str(base / 'test-restore')], check=True,
               env={'ASAN_OPTIONS': 'detect_leaks=0'})
