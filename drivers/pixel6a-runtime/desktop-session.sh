#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
test "$(id -u)" = 1000
test "$USER" = pixel6a
test "$XDG_RUNTIME_DIR" = /run/user/1000
export XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=Phosh:GNOME
export XDG_SESSION_DESKTOP=phosh DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus
export WLR_BACKENDS=drm,libinput WLR_RENDERER=pixman
export LD_LIBRARY_PATH= LIBGL_DRIVERS_PATH=
if [[ -f /run/pixel6a-gpu-ready ]]; then
    export WLR_RENDERER=gles2
    export WLR_RENDER_DRM_DEVICE=/dev/dri/renderD128 WLR_NO_HARDWARE_CURSORS=1
    export LD_LIBRARY_PATH=/usr/lib64/pixel6a-mesa-g78/lib
    export LIBGL_DRIVERS_PATH=/usr/lib64/pixel6a-mesa-g78/lib/dri
fi
export GSK_RENDERER=cairo XWAYLAND_NO_GLAMOR=1
export LIBSEAT_BACKEND=logind
for attempt in {1..50}; do
    test -S /run/user/1000/bus && break
    sleep 0.1
done
test -S /run/user/1000/bus
systemctl --user import-environment XDG_CURRENT_DESKTOP XDG_SESSION_DESKTOP \
    XDG_SESSION_TYPE LD_LIBRARY_PATH LIBGL_DRIVERS_PATH GSK_RENDERER XWAYLAND_NO_GLAMOR
exec /usr/bin/phosh-session
