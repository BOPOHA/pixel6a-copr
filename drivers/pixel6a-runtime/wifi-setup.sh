#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
test -f /.pixel6a-fedora-root
test "$(uname -r)" = 7.3.0-pixel6a.51.fc45.aarch64
release=51
version=$(rpm -q --qf '%{VERSION}-%{RELEASE}' "pixel6a-wifi-vendor-kernel$release")
case "$release:$version" in
    51:7.3-7.2.fc45) ;;
    *) exit 2 ;;
esac
grep -aq google,gs101-bluejay /sys/firmware/devicetree/base/compatible
rpm -V "pixel6a-wifi-vendor-kernel$release"
for file in brcmfmac4389c1-pcie.bin brcmfmac4389c1-pcie.txt brcmfmac4389c1-pcie.txt_ES21 brcmfmac4389c1-pcie.clm_blob; do
    test -s /usr/lib/firmware/updates/brcm/$file
done
test ! -d /sys/module/brcmfmac
test ! -d /sys/module/pcie_gs101
module_path() {
    file=$(modinfo -n "$1")
    case "$file" in /lib/modules/"$(uname -r)"/updates/pixel6a-wifi-vendor/*|/usr/lib/modules/"$(uname -r)"/updates/pixel6a-wifi-vendor/*) ;;
        *) exit 2 ;;
    esac
    test "$(modinfo -F vermagic "$file" | cut -d ' ' -f 1)" = "$(uname -r)"
    printf '%s\n' "$file"
}
pcie=$(module_path pixel6a_vendor_pcie)
wifi=$(module_path bcmdhd4389)
test -d /sys/module/pixel6a_vendor_pcie || insmod "$pcie"
test "$(cat /sys/bus/pci/devices/0000:01:00.0/vendor)" = 0x14e4
modprobe cfg80211
if test ! -d /sys/module/bcmdhd4389; then
    insmod "$wifi" firmware_path=updates/brcm/brcmfmac4389c1-pcie.bin \
        nvram_path=updates/brcm/brcmfmac4389c1-pcie.txt \
        clm_path=updates/brcm/brcmfmac4389c1-pcie.clm_blob dhd_intr=1
fi
rfkill unblock wlan
for attempt in $(seq 1 15); do
    test ! -e /sys/class/net/wlp1s0/phy80211 || break
    sleep 1
done
udevadm settle --timeout=10
test -e /sys/class/net/wlp1s0/phy80211
test ! -e /sys/class/net/wlan1
test ! -e /sys/class/net/aware_nmi0
ip link set wlp1s0 up
rm -f /run/NetworkManager/conf.d/95-pixel6a-vendor-test.conf
nmcli general reload
nmcli device set wlp1s0 managed yes
nmcli radio wifi on
available=0
for attempt in $(seq 1 30); do
    state=$(nmcli -g GENERAL.STATE device show wlp1s0)
    case "$state" in 30\ *|100\ *) available=1; break ;; esac
    sleep 0.5
done
test "$available" = 1
for unit in sshd.service; do systemctl is-active --quiet "$unit"; done
printf 'Wi-Fi version %s is ready with one station interface.\n' "$version"
