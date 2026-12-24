#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
test -f /.pixel6a-fedora-root
kernel=$(uname -r)
case "$kernel" in
    7.3.0-pixel6a.37.fc45.aarch64) release=37 ;;
    7.3.0-pixel6a.38.fc45.aarch64) release=38 ;;
    7.3.0-pixel6a.40.fc45.aarch64) release=40 ;;
    7.3.0-pixel6a.50.fc45.aarch64) release=50 ;;
    7.3.0-pixel6a.51.fc45.aarch64) release=51 ;;
    *) exit 2 ;;
esac
grep -aq google,gs101-bluejay /sys/firmware/devicetree/base/compatible
test "$(rpm -q --qf '%{VERSION}-%{RELEASE}' pixel6a-bluetooth-input-kernel$release)" = 7.3-1.fc45
firmware=/usr/lib/firmware/updates/brcm
test -s "$firmware/BCM.hcd"
for name in BCM4389C1.hcd BCM4389C1.google,gs101-bluejay.hcd; do
    cmp "$firmware/BCM.hcd" "$firmware/$name"
done
modprobe uhid
test -c /dev/uhid
if [[ "$release" == 51 ]]; then
    rpm -V pixel6a-runtime-modules
    helper=$(modinfo -n pixel6a-bt-baud-probe)
    test "$(modinfo -F vermagic "$helper" | cut -d ' ' -f 1)" = "$kernel"
    # Set the operating speed before the serial driver reads the Device Tree.
    if [[ ! -d /sys/module/pixel6a_bt_baud_probe ]]; then
        insmod "$helper"
    fi
    speed=/sys/firmware/devicetree/base/soc@0/usi@175b00c0/serial@175b0000/bluetooth/max-speed
    test "$(od -An -tu4 --endian=big "$speed" | tr -d '[:space:]')" = 921600
fi
if test ! -d /sys/module/pixel6a_bt_test; then
    modprobe pixel6a_bt_test enable=1
fi
modprobe hci_uart
systemctl start bluetooth.service
rfkill unblock bluetooth
ready=0
for attempt in $(seq 1 90); do
    if info=$(timeout 3 btmgmt --index 0 info 2>&1) &&
        grep -q 'addr ' <<< "$info" && ! grep -qi 'failed' <<< "$info" &&
        ! grep -q 'addr 00:00:00:00:00:00' <<< "$info"; then ready=1; break; fi
    sleep 1
done
test "$ready" = 1
busctl --system --timeout=10 set-property org.bluez /org/bluez/hci0 org.bluez.Adapter1 Powered b true
busctl --system --timeout=10 set-property org.bluez /org/bluez/hci0 org.bluez.Adapter1 Pairable b true
busctl --system --timeout=10 get-property org.bluez /org/bluez/hci0 org.bluez.Adapter1 Powered | grep -qx 'b true'
busctl --system --timeout=10 get-property org.bluez /org/bluez/hci0 org.bluez.Adapter1 Pairable | grep -qx 'b true'
for unit in sshd.service bluetooth.service; do
    systemctl is-active --quiet "$unit"
done
printf 'Bluetooth and UHID mouse input are ready.\n'
