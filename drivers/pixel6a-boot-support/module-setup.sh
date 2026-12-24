#!/usr/bin/bash
# SPDX-License-Identifier: MIT

check() {
    require_binaries bash ip blkid blockdev || return 1
    if [[ -n ${PIXEL6A_AUTHORIZED_KEYS:-} ]]; then
        require_binaries sshd /usr/libexec/openssh/sshd-session /usr/libexec/openssh/sshd-auth || return 1
    fi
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
    for unit in sysroot.mount systemd-fsck-root.service 'systemd-fsck@.service'; do
        command install -D -m 0644 "$moddir/verify-root.conf" \
            "$initdir/etc/systemd/system/$unit.d/50-pixel6a-verify-root.conf"
    done
    # Keep all UFS partitions read-only until root verification passes.
    command install -D -m 0644 "$moddir/99-pixel6a-storage.rules" \
        "$initdir/etc/udev/rules.d/99-pixel6a-storage.rules"

    [[ -n ${PIXEL6A_AUTHORIZED_KEYS:-} ]] || return 0
    [[ -s $PIXEL6A_AUTHORIZED_KEYS && -s ${PIXEL6A_SSH_HOST_KEY:-} ]] || {
        dfatal 'Initramfs SSH needs an authorized key and a host key.'
        return 1
    }
    inst_multiple sshd /usr/libexec/openssh/sshd-session /usr/libexec/openssh/sshd-auth \
        cat ls grep sed head tail dmesg lsblk findmnt uname date id
    command install -d -m 0755 "$initdir/usr/share/empty.sshd" "$initdir/run/sshd"
    command install -d -m 0700 "$initdir/root" "$initdir/root/.ssh"
    command install -D -m 0600 "$PIXEL6A_AUTHORIZED_KEYS" "$initdir/root/.ssh/authorized_keys"
    command install -D -m 0600 "$PIXEL6A_SSH_HOST_KEY" "$initdir/etc/ssh/ssh_host_ed25519_key"
    command install -D -m 0644 "$moddir/sshd_config" "$initdir/etc/ssh/pixel6a-sshd_config"
    command install -D -m 0644 "$moddir/pixel6a-sshd.service" "$initdir$systemdsystemunitdir/pixel6a-sshd.service"
    ln -s ../pixel6a-sshd.service "$initdir$systemdsystemunitdir/initrd.target.wants/"
    grep -q '^root:' "$initdir/etc/passwd" ||
        printf '%s\n' 'root:x:0:0:root:/root:/bin/bash' >> "$initdir/etc/passwd"
    grep -q '^sshd:' "$initdir/etc/passwd" ||
        printf '%s\n' 'sshd:x:74:74:SSH server:/usr/share/empty.sshd:/usr/sbin/nologin' >> "$initdir/etc/passwd"
    grep -q '^root:' "$initdir/etc/group" || printf '%s\n' 'root:x:0:' >> "$initdir/etc/group"
    grep -q '^sshd:' "$initdir/etc/group" || printf '%s\n' 'sshd:x:74:' >> "$initdir/etc/group"
    printf 'root:*:1:0:99999:7:::\nsshd:*:1:0:99999:7:::\n' > "$initdir/etc/shadow"
    chmod 0600 "$initdir/etc/shadow"
}
