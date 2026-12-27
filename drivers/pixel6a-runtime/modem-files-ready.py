#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Wait until the private modem file ports are open."""
import subprocess
import time
from pathlib import Path

required = {"/dev/umts_rfs0", "/dev/oem_ipc1", "/dev/oem_ipc0", "/dev/oem_ipc3"}
deadline = time.monotonic() + 10
while time.monotonic() < deadline:
    pid = subprocess.check_output(
        ["systemctl", "show", "pixel6a-cp-files.service", "--property=MainPID", "--value"],
        text=True, timeout=2).strip()
    opened = set()
    for fd in Path("/proc", pid, "fd").glob("*"):
        try:
            opened.add(str(fd.readlink()))
        except FileNotFoundError:
            continue
    if required <= opened:
        print("The modem file ports are open.")
        break
    time.sleep(0.1)
else:
    raise SystemExit("The modem file ports did not open in time.")
