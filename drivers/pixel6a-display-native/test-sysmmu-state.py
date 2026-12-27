#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
import re
import subprocess
import sys
import tempfile
from pathlib import Path

source = Path(sys.argv[1]).read_text()
function = re.search(r'static bool sysmmu_pruefe_ctrl\(.*?\n\{.*?\n\}', source, re.S)
assert function, 'The SysMMU check function is absent.'
code = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
typedef uint32_t u32;
#define REG_MMU_CTRL 0
#define REG_MMU_VERSION 1
#define MMU_CTRL_RESET 0x24
#define CTRL_MMU_ENABLE 1
#define MMU_VERSION_DPU 0x80200001
struct sysmmu_drvdata {
 u32 *sfrbase, ctrl_resume, n_ctrl_gleich, n_ctrl_abweichend, ctrl_abweichend;
 u32 attached_count[1], n_ctrl_unerwartet, resume_unerwartet, n_resume;
 u32 ctrl_zweit, version_unerwartet;
};
static bool lesen=true;
static u32 readl_relaxed(u32 *p) {return *p;}
''' + function[0] + r'''
int main(void) {
 u32 regs[2]={0,MMU_VERSION_DPU};
 struct sysmmu_drvdata d={.sfrbase=regs};
 assert(!sysmmu_pruefe_ctrl(&d));
 assert(!d.n_ctrl_unerwartet && d.n_ctrl_abweichend==1);
 regs[1]=0;
 assert(sysmmu_pruefe_ctrl(&d));
 assert(d.n_ctrl_unerwartet==1);
 regs[1]=MMU_VERSION_DPU; d.attached_count[0]=1;
 assert(sysmmu_pruefe_ctrl(&d));
 regs[0]=MMU_CTRL_RESET|CTRL_MMU_ENABLE;
 assert(!sysmmu_pruefe_ctrl(&d));
 regs[0]=MMU_CTRL_RESET; d.attached_count[0]=0;
 assert(!sysmmu_pruefe_ctrl(&d));
 regs[0]=CTRL_MMU_ENABLE;
 assert(sysmmu_pruefe_ctrl(&d));
 lesen=false; regs[1]=0;
 assert(!sysmmu_pruefe_ctrl(&d));
 return 0;
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-sysmmu-check-') as work:
    binary = str(Path(work) / 'sysmmu-check')
    subprocess.run(['clang', '-Wall', '-Wextra', '-Werror', '-x', 'c', '-', '-o', binary],
                   input=code, text=True, check=True)
    subprocess.run([binary], check=True)
print('SysMMU identity, translation, and hardware access checks passed.')
