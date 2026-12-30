#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test the camera driver's validation of saved pin values."""
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(sys.argv[1])
source = (root / 'pixel6a_camera_pmic.c').read_text()
start = source.index('static bool valid_restore(')
end = source.index('\n}', start) + 2
function = source[start:end]
code = '''#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
''' + function + '''
int main(void)
{
    unsigned long values[] = {0, 1, 258, 3, 516, 261};
    const unsigned int limits[] = {15, 1, 3, 3, 3, 3};
    unsigned int tests = 0;
    assert(valid_restore(values, 6)); tests++;
    assert(!valid_restore(values, 0)); tests++;
    assert(!valid_restore(values, 5)); tests++;
    assert(!valid_restore(values, 7)); tests++;
    for (unsigned int i = 0; i < 6; i++) {
        unsigned long saved = values[i];
        values[i] = (limits[i] + 1UL) << 8 | i;
        assert(!valid_restore(values, 6)); tests++;
        values[i] = saved ^ 0x80;
        assert(!valid_restore(values, 6)); tests++;
        values[i] = saved;
    }
    values[0] = 3 << 8;
    values[2] = 3 << 8 | 2;
    assert(valid_restore(values, 6)); tests++;
    printf("%u saved camera pin cases pass.\\n", tests);
}
'''
with tempfile.TemporaryDirectory(prefix='pixel6a-camera-state-') as folder:
    work = Path(folder)
    (work / 'test.c').write_text(code)
    subprocess.run(['clang', '-std=c11', '-Wall', '-Wextra', '-Werror', '-O2', str(work / 'test.c'), '-o', str(work / 'test')], check=True)
    subprocess.run([str(work / 'test')], check=True)
