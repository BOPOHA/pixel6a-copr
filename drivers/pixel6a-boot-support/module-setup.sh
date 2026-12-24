#!/usr/bin/bash
# SPDX-License-Identifier: MIT

check() {
    require_binaries bash ip blkid blockdev || return 1
}

depends() {
    printf '%s\n' 'systemd-initrd systemd-udevd rootfs-block'
}

installkernel() {
    instmods -o libcomposite usb_f_ecm usb_f_rndis u_ether dwc3 dwc3_exynos
}

install() {
    inst_multiple bash ip mount umount mountpoint modprobe mkdir rmdir rm ln \
        readlink sleep blkid blockdev mktemp udevadm
    inst_simple /usr/libexec/pixel6a-usb /usr/libexec/pixel6a-usb
    command install -D -m 0755 "$moddir/verify-root.sh" "$initdir/usr/libexec/pixel6a-verify-root"
    for unit in pixel6a-usb.service pixel6a-verify-root.service; do
        command install -D -m 0644 "$moddir/$unit" "$initdir$systemdsystemunitdir/$unit"
    done
    mkdir -p "$initdir$systemdsystemunitdir/initrd.target.wants"
    ln -s ../pixel6a-usb.service "$initdir$systemdsystemunitdir/initrd.target.wants/"
    for unit in sysroot.mount 'systemd-fsck@.service'; do
        command install -D -m 0644 "$moddir/verify-root.conf" \
            "$initdir/etc/systemd/system/$unit.d/50-pixel6a-verify-root.conf"
    done
    # Keep all UFS partitions read-only until root verification passes.
    command install -D -m 0644 "$moddir/99-pixel6a-storage.rules" \
        "$initdir/etc/udev/rules.d/99-pixel6a-storage.rules"
}
