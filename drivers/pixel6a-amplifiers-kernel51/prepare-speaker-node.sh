#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
umask 077

dts=${1:?Set the speaker overlay source.}
module=${2:?Set the speaker module source.}
output=${3:?Set the speaker module build directory.}
mkdir -p "$output"

dtc -I dts -O dtb "$dts" -o "$output/bluejay-speakers.dtbo"
cp -- "$module" "$output/pixel6a_speaker_node.c"
printf 'obj-m := pixel6a_speaker_node.o\n' > "$output/Kbuild"
python3 - "$output" <<'PY'
from pathlib import Path
import sys

output = Path(sys.argv[1])
overlay = (output / 'bluejay-speakers.dtbo').read_bytes()
with (output / 'bluejay_alsa_fdt.h').open('w') as header:
    header.write('static const unsigned char bluejay_alsa_fdt[] __aligned(8) = {\n')
    for offset in range(0, len(overlay), 12):
        values = ', '.join(f'0x{byte:02x}' for byte in overlay[offset:offset + 12])
        header.write(f'    {values},\n')
    header.write('};\n')
PY
