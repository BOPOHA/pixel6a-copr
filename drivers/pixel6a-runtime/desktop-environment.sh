#!/usr/bin/bash
# SPDX-License-Identifier: MIT
export XDG_RUNTIME_DIR=/run/user/1000
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus
export WAYLAND_DISPLAY=wayland-0 PULSE_SERVER=unix:/run/user/1000/pulse/native
