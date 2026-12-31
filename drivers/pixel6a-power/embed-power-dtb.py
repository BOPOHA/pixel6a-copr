#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Build a domain overlay and align the embedded FDT."""
from pathlib import Path
import subprocess
import sys
source,output,includes=map(Path,sys.argv[1:4])
domain=sys.argv[4]
assert domain in ("gdc","mcsc","bo","g3aa","tnr","tpu")
text=subprocess.check_output(['clang','-E','-x','assembler-with-cpp','-nostdinc','-undef','-D__DTS__','-I',str(includes),str(source)])
data=subprocess.check_output(['dtc','-@','-I','dts','-O','dtb'],input=text)
lines=['// SPDX-License-Identifier: GPL-2.0-only','static unsigned char DOMAIN_fdt[] __aligned(8) = {']
for start in range(0,len(data),16):
    lines.append('    '+','.join(f'0x{value:02x}' for value in data[start:start+16])+',')
lines.append('};')
output.write_text(('\n'.join(lines)+'\n').replace('DOMAIN',domain))
