#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -Eeuo pipefail
trap 'printf "GPU startup failed at line %s with status %s.\n" "$LINENO" "$?" >&2' ERR
test -f /.pixel6a-fedora-root
case "$(uname -r)" in
    7.3.0-pixel6a.50.fc45.aarch64) release=50 ;;
    7.3.0-pixel6a.51.fc45.aarch64) release=51 ;;
    *) exit 2 ;;
esac
for unit in sshd pixel6a-cpu-guard pixel6a-display-setup pixel6a-audio-setup; do systemctl is-active --quiet "$unit"; done
case "$(rpm -q --qf '%{VERSION}-%{RELEASE}' pixel6a-gpu-kernel$release)" in
    7.3-1.fc45) ;;
    7.3-2.fc45) test "$release" = 51 ;;
    *) exit 2 ;;
esac
case "$(rpm -q --qf '%{VERSION}-%{RELEASE}' pixel6a-mesa-g78)" in
    26.3.2-3.fc45|26.3.2-4.fc45|26.3.2-5.fc45) ;;
    *) exit 2 ;;
esac
rpm -V pixel6a-gpu-kernel$release pixel6a-mesa-g78
base=/usr/share/pixel6a/runtime
rpm -V pixel6a-runtime-modules
python3 /usr/libexec/pixel6a/prepare-gpu-overlay.py > /run/pixel6a-gpu50.dts
diff -B "$base/gpu.dts" /run/pixel6a-gpu50.dts
test ! -d /sys/module/panfrost
test ! -d /sys/module/gpu_node
test "$(modinfo -F vermagic "$(modinfo -n gpu-node)" | cut -d ' ' -f1)" = "$(uname -r)"
file=$(modinfo -n panfrost)
case "$file" in */updates/pixel6a-gpu/panfrost.ko*) ;; *) exit 2 ;; esac
for module in $(modinfo -F depends "$file" | tr ',' ' '); do modprobe "$module"; done
modprobe governor_simpleondemand
insmod "$file"
modprobe gpu-node enable=1
for attempt in $(seq 1 30); do test ! -c /dev/dri/renderD128 || break; sleep 0.5; done
test -c /dev/dri/renderD128
for file in /sys/bus/platform/devices/1c500000.gpu/devfreq/*/{cur_freq,min_freq,max_freq}; do test "$(cat "$file")" = 151000000; done
LD_LIBRARY_PATH=/usr/lib64/pixel6a-mesa-g78/lib LIBGL_DRIVERS_PATH=/usr/lib64/pixel6a-mesa-g78/lib/dri timeout 20 /usr/libexec/pixel6a/gpu-render-check
touch /run/pixel6a-gpu-ready
for unit in sshd pixel6a-cpu-guard pixel6a-display-setup pixel6a-audio-setup; do systemctl is-active --quiet "$unit"; done
for control in 'PCM Playback Switch' 'Main AMP Enable Switch' 'R Main AMP Enable Switch'; do amixer -c0 cget name="$control" > /run/pixel6a-gpu-control; grep -q values=off /run/pixel6a-gpu-control; done
printf 'Signed G78 shaders pass at fixed 151 MHz. Audio stays muted.\n'
