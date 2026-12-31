#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test the actual timed AoC read wrapper without hardware."""
from pathlib import Path
import subprocess
import sys

source = Path('drivers/soc/google/aoc/aoc_service_core.c').read_text()
start = source.index('ssize_t aoc_service_read_timeout(')
end = source.index('EXPORT_SYMBOL_GPL(aoc_service_read_timeout);', start)
Path('read-timeout-function.h').write_text(source[start:end])
subprocess.run(['clang', '-std=c11', '-O2', '-UNDEBUG', '-Wall', '-Wextra',
                '-Werror', '-Wno-unused-parameter', '-I.', sys.argv[1],
                '-o', 'aoc-read-timeout-test'], check=True)
subprocess.run(['./aoc-read-timeout-test'], check=True)
