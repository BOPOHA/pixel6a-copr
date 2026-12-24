#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -Eeuo pipefail
trap 'printf "Display startup failed at line %s with status %s.\n" "$LINENO" "$?" >&2' ERR
test -f /.pixel6a-fedora-root
kernel=$(uname -r)
case "$kernel" in
    7.3.0-pixel6a.40.fc45.aarch64) release=40 ;;
    7.3.0-pixel6a.50.fc45.aarch64) release=50 ;;
    7.3.0-pixel6a.51.fc45.aarch64) release=51 ;;
    *) exit 2 ;;
esac
base=/usr/share/pixel6a/runtime
driver_release=$(rpm -q --qf '%{VERSION}-%{RELEASE}' pixel6a-display-native-kernel$release)
display_options=()
case "$release:$driver_release" in
    51:7.3-5.fc45|51:7.3-6.fc45) display_options=(dsim_keep=0 decon_keep=0) ;;
    *:7.3-4.fc45) ;;
    *) exit 2 ;;
esac
rpm -V pixel6a-display-native-kernel$release
for unit in sshd.service pixel6a-cpu-guard.service pixel6a-audio-setup.service; do
    systemctl is-active --quiet "$unit"
done
test "$(cat /run/pixel6a-speaker-calibration-ready)" = verified
grep -q '^CmaTotal: *131072 kB' /proc/meminfo
for name in gs101_drm pixel6a_sysmmu pixel6a_bluejay_panel display_dsi_node; do
    test ! -d "/sys/module/$name"
done
rpm -V pixel6a-runtime-modules
for name in display-dsi-node display-dsi-read; do
    test "$(modinfo -F vermagic "$(modinfo -n "$name")" | cut -d ' ' -f1)" = "$kernel"
done
PIXEL6A_DISPLAY_COMPONENTS=1 python3 /usr/libexec/pixel6a/prepare-dsi-overlay.py > /run/pixel6a-display40.dts
diff -B "$base/display.dts" /run/pixel6a-display40.dts
modprobe pixel6a_display_handoff enable=1
install -d /run/modprobe.d
printf 'blacklist panel_samsung_s6e3fc3_6a\ninstall panel_samsung_s6e3fc3_6a /usr/bin/true\n' > /run/modprobe.d/pixel6a-native-panel.conf
modprobe pixel6a-sysmmu durchlass=1
modprobe gs101-drm dsi_probe_only=0 hibernation=0 pd_keep=1 "${display_options[@]}"
modprobe pixel6a-bluejay-panel
modprobe display-dsi-node enable=1
for device in 1c100000.sysmmu 1c110000.sysmmu 1c120000.sysmmu \
    1c0b0000.dpp 1c300000.display-controller 1c2c0000.dsi; do
    ready=no
    for attempt in $(seq 1 30); do
        if test -L "/sys/bus/platform/devices/$device/driver"; then ready=yes; break; fi
        sleep 0.5
    done
    test "$ready" = yes
done
printf 'gs101-drm\n' > /sys/bus/platform/drivers_probe
test -L /sys/bus/platform/devices/gs101-drm/driver
grep -q gs101-drmdrmfb /proc/fb
for unit in sshd.service pixel6a-cpu-guard.service; do
    systemctl is-active --quiet "$unit"
done
test "$(cat /sys/class/drm/card*-DSI-*/status)" = connected
modprobe display-dsi-read
test "$(cat /sys/module/display_dsi_read/parameters/power_state)" = 159
cat /sys/module/display_dsi_read/parameters/brightness
rmmod display_dsi_read
for control in 'PCM Playback Switch' 'Main AMP Enable Switch' 'R Main AMP Enable Switch'; do
    amixer -c0 cget name="$control" > /run/pixel6a-display40-control
    grep -q values=off /run/pixel6a-display40-control
done
printf 'Signed native display startup passes. Audio stays muted at minimum volume.\n'
