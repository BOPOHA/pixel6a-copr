#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -Eeuo pipefail
test "$(uname -r)" = 7.3.0-pixel6a.fc45.aarch64
for unit in sshd pixel6a-cpu-guard pixel6a-display-setup pixel6a-gpu-setup; do systemctl is-active --quiet "$unit"; done
rpm -V pixel6a-camera-gpio
test ! -d /sys/module/gpio_s2mpg11
test ! -L /sys/bus/platform/devices/s2mpg11-gpio/driver
file=$(modinfo -n gpio_s2mpg11)
case "$file" in */updates/pixel6a-camera-gpio/gpio-s2mpg11.ko*) ;; *) exit 2 ;; esac
test "$(modinfo -F vermagic "$file" | cut -d ' ' -f1)" = "$(uname -r)"
insmod "$file" enable=1
test "$(cat /sys/module/gpio_s2mpg11/parameters/output_state)" = 0
test "$(cat /sys/module/gpio_s2mpg11/parameters/direction_state)" = 63
python3 /usr/libexec/pixel6a/gpio-chip-check.py
for unit in sshd pixel6a-cpu-guard pixel6a-display-setup pixel6a-gpu-setup; do systemctl is-active --quiet "$unit"; done
printf 'Signed camera GPIO registration passes. No line or camera supply was enabled.\n'
