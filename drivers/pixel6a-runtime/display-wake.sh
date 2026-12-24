#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
test -f /.pixel6a-fedora-root
test "$(uname -r)" = 7.3.0-pixel6a.51.fc45.aarch64
set -a
source /usr/libexec/pixel6a/desktop-environment.sh
set +a
exec python3 /usr/libexec/pixel6a/display-wake.py
