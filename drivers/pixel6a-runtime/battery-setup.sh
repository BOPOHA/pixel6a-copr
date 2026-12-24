#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
test -f /.pixel6a-fedora-root
test "$(uname -r)" = 7.3.0-pixel6a.51.fc45.aarch64
grep -aq google,gs101-bluejay /sys/firmware/devicetree/base/compatible
battery=/sys/class/power_supply/max170xx_battery
charger=/sys/class/power_supply/max77759-charger
for attempt in {1..30}; do
    test -r "$charger/charge_behaviour" && test -r /sys/bus/nvmem/devices/0-00501/nvmem && break
    sleep 1
done
test -r "$charger/charge_behaviour"
test -r /sys/bus/nvmem/devices/0-00501/nvmem
restore_policy() {
    systemctl start pixel6a-charge-policy.timer
}
trap restore_policy EXIT
systemctl stop pixel6a-charge-policy.timer
/usr/libexec/pixel6a/charge-policy inhibit
if test ! -d "$battery"; then
    rpm -V pixel6a-battery-kernel51
    helper=$(modinfo -n pixel6a-gauge-init)
    test "$(modinfo -F vermagic "$helper" | cut -d ' ' -f1)" = "$(uname -r)"
    before=$(sha256sum /sys/bus/nvmem/devices/0-00501/nvmem)
    printf 'Gauge startup input: USB online=%s. Charge inhibit is verified.\n' "$(cat "$charger/online")"
    insmod "$helper" apply=1
    test "$(sha256sum /sys/bus/nvmem/devices/0-00501/nvmem)" = "$before"
    state=$(cat /sys/module/pixel6a_gauge_init/parameters/state)
    printf 'Gauge model initialized=%s. Learned state restored=%s.\n' \
        "$(cat /sys/module/pixel6a_gauge_init/parameters/initialized)" \
        "$(cat /sys/module/pixel6a_gauge_init/parameters/restored)"
    test "$((state & 2))" = 0
    modprobe max17042-battery
    test -d "$battery" || printf '1-0036\n' > /sys/bus/i2c/drivers/max17042/bind
    rmmod pixel6a_gauge_init
fi
test "$(cat "$battery/present")" = 1
test "$(cat "$battery/health")" = Good
capacity=$(cat "$battery/capacity")
temperature=$(cat "$battery/temp")
voltage=$(cat "$battery/voltage_now")
test "$capacity" -ge 0 && test "$capacity" -le 100
test "$temperature" -ge 0 && test "$temperature" -lt 600
test "$voltage" -ge 3000000 && test "$voltage" -le 4450000
systemctl start pixel6a-charge-policy.timer
/usr/libexec/pixel6a/charge-policy apply
if test "$capacity" -ge 80 || test "$temperature" -lt 100 || test "$temperature" -ge 400; then
    grep -qF '[inhibit-charge]' "$charger/charge_behaviour"
fi
printf 'Battery reporting and protected charge startup pass: %s percent, %s tenths C.\n' "$capacity" "$temperature"
