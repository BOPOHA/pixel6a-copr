#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
set -a
source /usr/libexec/pixel6a/desktop-environment.sh
set +a
export PULSE_SERVER=unix:/run/user/1000/pulse/native
export XDG_CURRENT_DESKTOP=Phosh:GNOME
exec python3 /usr/libexec/pixel6a/media-keys.py
