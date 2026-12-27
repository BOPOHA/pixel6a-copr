#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
umask 077

test -f /.pixel6a-fedora-root
/usr/libexec/pixel6a/running-kernel.py
grep -zqx 'google,gs101-bluejay' /sys/firmware/devicetree/base/compatible
exec 9>/run/pixel6a-modem-setup.lock
flock -n 9
for unit in sshd pixel6a-cpu-guard pixel6a-charge-policy.timer; do
    systemctl is-active --quiet "$unit"
done
/usr/libexec/pixel6a/prepare-modem-inputs.py
/usr/libexec/pixel6a/prepare-modem-files.py
for module in pixel6a_modem pixel6a_modem_bus pixel6a_modem_cpif pixel6a_cpif boot_device_spi shm_ipc; do
    path=$(modinfo -n "$module")
    case "$path" in */modules/"$(uname -r)"/updates/pixel6a-modem/*) ;; *) exit 1 ;; esac
    test "$(modinfo -F vermagic "$path" | cut -d ' ' -f 1)" = "$(uname -r)"
done
# The Wi-Fi service owns the shared PCIe module. Keep it loaded.
test -d /sys/module/pixel6a_vendor_pcie
printf '1\n' > /sys/module/pixel6a_vendor_pcie/parameters/modem
install -d -m 0755 /usr/lib/firmware/pixel6a
prepare_overlay() {
    local kind=$1
    /usr/libexec/pixel6a/prepare-modem-nodes.py "$kind" > "/run/pixel6a-modem/$kind.dts"
    dtc -@ -I dts -O dtb -o "/usr/lib/firmware/pixel6a/modem-$kind.dtbo" "/run/pixel6a-modem/$kind.dts"
}
if [[ ! -d /sys/module/pixel6a_modem_bus ]]; then
    modprobe pixel6a_modem enable=1
    for name in memory_region_mask reserved_memory_mask; do
        test "$(cat "/sys/module/pixel6a_modem/parameters/$name")" = 15
    done
    rmmod pixel6a_modem
    prepare_overlay bus
    modprobe boot_device_spi
    modprobe pixel6a_modem_bus enable=1
fi
test -d /sys/bus/pci/devices/0001:00:00.0
if [[ ! -d /sys/module/pixel6a_modem_cpif ]]; then
    prepare_overlay cpif
    modprobe shm_ipc
    modprobe pixel6a_modem_cpif enable=1
fi
modprobe pixel6a_cpif
for port in umts_boot0 umts_ipc0 umts_rfs0 oem_ipc0 oem_ipc1 oem_ipc3; do
    test -c "/dev/$port"
done
# Keep attached drivers loaded. Stop and restart the phone to remove them.
printf 'Pixel 6a modem inputs and kernel ports are ready.\n'
