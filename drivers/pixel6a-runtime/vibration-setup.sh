#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail

test -f /.pixel6a-fedora-root
kver=7.3.0-pixel6a.fc45.aarch64
test "$(uname -r)" = "$kver"
grep -zqx 'google,gs101-bluejay' /sys/firmware/devicetree/base/compatible
exec 9>/run/pixel6a-vibration-setup.lock
flock -n 9

remove_modules() {
    for module in pixel6a_vibration_node pixel6a_cs40l26; do
        if [[ -d /sys/module/$module ]]; then
            timeout --kill-after=5 20 rmmod "$module" || return 1
        fi
    done
}
if [[ ${1:-start} == stop ]]; then
    remove_modules
    exit 0
fi
[[ ${1:-start} == start ]]
/usr/libexec/pixel6a/running-kernel.py
for unit in sshd.service pixel6a-cpu-guard.service pixel6a-audio-setup.service; do
    systemctl is-active --quiet "$unit"
done
if grep -Eq '^pixel6a_(vibration|vibration_node|cs40l26) ' /proc/modules; then
    printf 'Remove manual vibration modules before service startup.\n' >&2
    exit 1
fi
for module in pixel6a_vibration_node pixel6a_cs40l26; do
    path=$(modinfo -n "$module")
    case "$path" in */modules/"$kver"/updates/pixel6a-vibration/"$module".ko*) ;; *) exit 1 ;; esac
    [[ $(modinfo -F vermagic "$path" | cut -d' ' -f1) == "$kver" ]]
done
/usr/libexec/pixel6a/extract-vibration-firmware.py
cleanup() {
    local rc=$?
    trap - EXIT
    if [[ $rc != 0 ]]; then
        remove_modules || rc=1
    fi
    exit "$rc"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
timeout --kill-after=5 20 modprobe pixel6a_cs40l26 enable=1
timeout --kill-after=5 20 modprobe pixel6a_vibration_node enable=1
shopt -s nullglob
for attempt in $(seq 1 40); do
    controllers=(/sys/bus/i2c/drivers/cs40l26/*-0043)
    inputs=()
    for path in /sys/class/input/event*/device/name; do
        if [[ $(< "$path") == pixel6a-vibration ]]; then inputs+=("${path%/device/name}"); fi
    done
    [[ ${#controllers[@]} == 1 && ${#inputs[@]} == 1 ]] && break
    sleep 0.5
done
[[ ${#controllers[@]} == 1 && ${#inputs[@]} == 1 ]]
[[ $(< "${controllers[0]}/default/dsp_state") == 2 ]]
[[ $(< "${controllers[0]}/default/vibe_state") == 0 ]]
udevadm settle --timeout=10
printf 'The protected vibration driver is ready. No effect was sent.\n'
