#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Check the full-mode PLL against the published link frequency."""
from pathlib import Path
import re

source = Path(__file__).with_name('imx363.c').read_text()
mode = source.split('static const struct cci_reg_sequence mode_4032x3024_regs[] = {', 1)[1].split('};', 1)[0]
registers = {int(address, 16): int(value, 0) for address, value in
             re.findall(r'\{CCI_REG8\(0x([0-9A-Fa-f]+)\), (0x[0-9A-Fa-f]+|[0-9]+)\}', mode)}
word = lambda address: registers[address] * 256 + registers[address + 1]
assert word(0x034c) == 4032 and word(0x034e) == 3024
assert registers[0x0114] == 3
assert registers[0x0112] == 10 and registers[0x0113] == 10
link = 24576000 * word(0x030e) // registers[0x030d] // registers[0x030b] // 2
menu = source.split('link_freq_menu_items_24_576[] = {', 1)[1].split('}', 1)[0]
assert menu.strip() == f'{link}ULL' and link == 685056000
start = source.split('static int imx363_start_streaming', 1)[1].split('/* Stop streaming */', 1)[0]
assert start.index('/* Apply default values of current mode */') < start.index('0x1893') < start.index('__v4l2_ctrl_handler_setup')
assert 'link_cfg = &link_freq_cfgs->link_cfg[imx363->lane_mode_idx];' in source
print('IMX363 full-mode geometry, RAW10 lanes, PLL link, and INCK order pass.')
