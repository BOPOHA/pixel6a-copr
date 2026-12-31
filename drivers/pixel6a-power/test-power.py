#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check the shared power callbacks against each public domain table."""
from pathlib import Path
import json,re,subprocess
source=Path('power-domain.h').read_text()
functions=[]
for name in ('clocks_on','clocks_off','secure_power','set_power','save_context','restore_power','domain_on','domain_off'):
    start=re.search(r'static (?:int|void) '+name+r'\(',source).start()
    opening=source.index('{',start)
    depth=1;end=opening+1
    while depth:
        depth+=(source[end]=='{')-(source[end]=='}');end+=1
    functions.append(source[start:end])
for domain,expected_clocks in (('gdc',3),('mcsc',2),('bo',1),('g3aa',1),('tnr',1)):
    wrapper=Path('pixel6a_'+domain+'_power.c').read_text()
    audit=json.loads(Path('source-audit.json' if domain=='gdc' else domain+'-source-audit.json').read_text())
    defines='\n'.join(re.findall(r'^#define .*$',wrapper,re.M))+'\n'
    defines+=f'#define EXPECTED_CLOCKS {expected_clocks}\n#define EXPECTED_REGISTERS {len(audit["save_registers"])}\n'
    for field,key in (('CONFIG','config'),('STATUS','status'),('SECURE','secure_state_address')):
        defines+=f'#define EXPECTED_{field} {audit[key]}\n'
    assert len(re.findall(r'\.id =',wrapper))==expected_clocks
    header=Path(domain+'-save.h').read_text()
    rows=[(int(region),int(offset,16),int(mask,16)) for region,offset,mask in re.findall(r'\{\s*(\d),\s*(0x[0-9a-f]+),\s*(0x[0-9a-f]+)\s*\}',header)]
    assert rows==[(r['region'],r['offset'],r['mask']) for r in audit['save_registers']]
    defines += '#undef DOMAIN_PRE_OFF\n#define DOMAIN_PRE_OFF() 0\n#define DOMAIN_RESTORE_STEP(index) 0\n'
    code=defines+Path('test-power.c').read_text().replace('/* ACTUAL_FUNCTIONS */','\n'.join(functions))
    path=Path(domain+'-test.c');path.write_text(code)
    subprocess.run(['clang','-std=gnu11','-Wall','-Wextra','-Werror','-Wno-unused-parameter',str(path),'-o',domain+'-test'],check=True)
    subprocess.run(['./'+domain+'-test'],check=True)
