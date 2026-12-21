#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
test -f /.pixel6a-fedora-root
kver=7.3.0-pixel6a.51.fc45.aarch64
test "$(uname -r)" = "$kver"
rpm -q pixel6a-nfc-kernel40 > /dev/null
module=$(modinfo -n pixel6a_st21nfc)
test "$(modinfo -F vermagic "$module" | cut -d' ' -f1)" = "$kver"
case "$module" in */updates/pixel6a-nfc/pixel6a_st21nfc.ko*) ;; *) exit 2 ;; esac
recovery=pixel6a-nfc-setup-return-$(date -u +%s)-$$
systemd-run --quiet --collect --unit="$recovery" --on-active=180s \
    /usr/bin/systemctl --force --reboot-argument=bootloader reboot
modprobe pixel6a_nfc_test enable=1
modprobe pixel6a_st21nfc
for attempt in $(seq 1 20); do
    devices=(/sys/class/nfc/nfc[0-9]*)
    test ! -e "${devices[0]}" || break
    sleep 0.5
done
test "${#devices[@]}" = 1
test -e "${devices[0]}"
rfkill unblock nfc
for unit in sshd.service pixel6a-native-phosh.service pixel6a-cpu-guard.service; do
    systemctl is-active --quiet "$unit"
done
systemctl stop "$recovery.timer"
printf 'Guarded NFC setup is ready. No card command was sent.\n'
