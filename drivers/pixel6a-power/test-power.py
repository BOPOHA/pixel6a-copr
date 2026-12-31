#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test the actual GDC power callbacks and their error paths."""
from pathlib import Path
import re
import subprocess
source=Path('pixel6a_gdc_power.c').read_text()
functions=[]
for name in ('clocks_on','clocks_off','secure_power','set_power','save_context','restore_power','domain_on','domain_off'):
    start=re.search(r'static (?:int|void) '+name+r'\(',source).start()
    opening=source.index('{',start)
    depth=1
    end=opening+1
    while depth:
        depth+=(source[end]=='{')-(source[end]=='}')
        end+=1
    functions.append(source[start:end])
Path('power-test.c').write_text(Path('test-power.c').read_text().replace('/* ACTUAL_FUNCTIONS */','\n'.join(functions)))
subprocess.run(['clang','-std=gnu11','-Wall','-Wextra','-Werror','-Wno-unused-parameter','power-test.c','-o','power-test'],check=True)
subprocess.run(['./power-test'],check=True)
