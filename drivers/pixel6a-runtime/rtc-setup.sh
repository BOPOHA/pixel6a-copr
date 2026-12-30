#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail

test -f /.pixel6a-fedora-root
kver=7.3.0-pixel6a.fc45.aarch64
test "$(uname -r)" = "$kver"
grep -zqx 'google,gs101-bluejay' /sys/firmware/devicetree/base/compatible
/usr/libexec/pixel6a/running-kernel.py
exec 9>/run/pixel6a-rtc-setup.lock
flock -n 9
path=$(modinfo -n pixel6a_rtc)
case "$path" in */modules/"$kver"/updates/pixel6a-rtc/pixel6a_rtc.ko*) ;; *) exit 1 ;; esac
[[ $(modinfo -F vermagic "$path" | cut -d' ' -f1) == "$kver" ]]
loaded=false
cleanup() {
    local rc=$?
    trap - EXIT
    if [[ $rc != 0 ]] && $loaded; then
        timeout --kill-after=5 20 rmmod pixel6a_rtc || rc=1
    fi
    exit "$rc"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

if [[ ! -d /sys/module/pixel6a_rtc ]]; then
    [[ ! -e /dev/rtc0 ]]
    timeout --kill-after=5 20 modprobe pixel6a_rtc enable=1 latch=1 interface=1 write_time=1 alarm=1 wake_alarm=1
    loaded=true
fi
for field in enable latch interface valid advancing write_time alarm wake_alarm; do
    [[ $(< "/sys/module/pixel6a_rtc/parameters/$field") == Y ]]
done
for attempt in {1..20}; do
    [[ ! -c /dev/rtc0 ]] || break
    sleep 0.1
done
[[ -c /dev/rtc0 ]]
[[ $(basename "$(readlink -f /sys/class/rtc/rtc0/device/driver)") == pixel6a-rtc ]]
[[ -e /sys/class/rtc/rtc0/wakealarm ]]
[[ $(< /sys/class/rtc/rtc0/device/power/wakeup) == enabled ]]
[[ $(< /sys/module/pixel6a_rtc/parameters/alarm_irq) -gt 0 ]]
/usr/libexec/pixel6a/rtc-check.py --advance-system-time
printf 'Pixel 6a RTC startup passed. The module stays loaded.\n'
