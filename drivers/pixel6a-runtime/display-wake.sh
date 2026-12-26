#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
test -f /.pixel6a-fedora-root
test "$(uname -r)" = 7.3.0-pixel6a.fc45.aarch64
set -a
source /usr/libexec/pixel6a/desktop-environment.sh
set +a
exec /usr/libexec/pixel6a/session.py run python3 /usr/libexec/pixel6a/display-wake.py
