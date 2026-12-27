#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Test native packet channel classification with the build profile."""
import re
import subprocess
import tempfile
from pathlib import Path

root = Path("cpif")
functions = []
for header, name in (("exynos_ipc.h", "exynos_ps_ch"),
                     ("sipc5.h", "sipc_ps_ch")):
    source = (root / "include" / header).read_text()
    match = re.search(r"static inline bool " + name + r"\(u8 ch\)\n\{.*?\n\}",
                      source, re.S)
    if not match:
        raise SystemExit("The native packet channel function is missing.")
    functions.append(match[0])
source = r"""
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
typedef uint8_t u8;
#include "fedora-profile.h"
#include "fedora-include/dt-bindings/soc/google/exynos-cpif.h"
#define IS_ENABLED(option) (option)
_Static_assert(CONFIG_CP_PKTPROC == 1, "The download packet queue is required.");
_Static_assert(CONFIG_CP_PKTPROC_UL == 1, "The upload packet queues are required.");
""" + "\n".join(functions) + r"""
int main(void)
{
    for (unsigned int channel = 181; channel < 211; channel++) {
        assert(exynos_ps_ch(channel));
        assert(sipc_ps_ch(channel));
    }
    const u8 control[] = {0, 41, 129, 180, 212, 241, 245, 246};
    for (unsigned int i = 0; i < sizeof(control); i++) {
        assert(!exynos_ps_ch(control[i]));
        assert(!sipc_ps_ch(control[i]));
    }
    return 0;
}
"""
with tempfile.TemporaryDirectory() as temporary:
    binary = str(Path(temporary) / "channels")
    subprocess.run(["clang", "-std=c11", "-Wall", "-Wextra", "-Werror",
                    "-UNDEBUG", "-I", str(root.resolve()), "-x", "c", "-",
                    "-o", binary], input=source, text=True, check=True)
    subprocess.run([binary], check=True)
print("Native modem packet channel tests passed.")
