#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
test -f /.pixel6a-fedora-root
test "$(uname -r)" = 7.3.0-pixel6a.51.fc45.aarch64
test "$(rpm -q --qf '%{VERSION}-%{RELEASE}' pixel6a-gpu-kernel51)" = 7.3-2.fc45
rpm -V pixel6a-gpu-kernel51
file=$(readlink -f "$(modinfo -n gpu_thermal_read)")
case "$file" in /usr/lib/modules/7.3.0-pixel6a.51.fc45.aarch64/updates/pixel6a-gpu/gpu-thermal-read.ko*) ;; *) exit 2 ;; esac
test "$(modinfo -F vermagic "$file" | cut -d ' ' -f1)" = "$(uname -r)"
modprobe gpu_thermal_read enable=1
python3 - <<'PY'
from pathlib import Path
import json
base = Path('/sys/module/gpu_thermal_read/parameters')
sample = {key: int((base / key).read_text())
          for key in ('temperature', 'g3d_rate', 'l2_rate')}
assert 10000 <= sample['temperature'] <= 125000, sample
assert sample['g3d_rate'] == 151000000, sample
assert sample['l2_rate'] == 302000000, sample
print(json.dumps(sample))
PY
printf 'The signed GPU sensor is available. Fixed clock rates stay unchanged.\n'
