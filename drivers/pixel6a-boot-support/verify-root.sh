#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail

die() { printf '%s\n' "$*" >&2; exit 1; }

udevadm settle --timeout=20 || die 'UFS device detection did not complete.'
target=$(readlink -f /dev/disk/by-partlabel/userdata)
[[ -b $target && $target =~ ^/dev/sd[a-z]+[0-9]+$ ]] || die 'The userdata partition was not found.'
[[ $(blkid -c /dev/null -t PARTLABEL=userdata -o device) == "$target" ]] ||
    die 'Use exactly one partition with PARTLABEL=userdata.'
[[ $(blkid -p -s TYPE -o value "$target") == ext4 ]] || die 'Userdata must contain an ext4 filesystem.'

read -ra cmdline < /proc/cmdline
root_args=()
for arg in "${cmdline[@]}"; do
    [[ $arg != root=* ]] || root_args+=("${arg#root=}")
done
[[ ${#root_args[@]} == 1 && ${root_args[0]} == UUID=* ]] || die 'Use one root=UUID boot parameter.'
[[ $(blkid -p -s UUID -o value "$target") == "${root_args[0]#UUID=}" ]] ||
    die 'Userdata does not match the boot image UUID.'
[[ $(blockdev --getro "$target") == 1 ]] || die 'Keep userdata read-only until verification passes.'

probe=$(mktemp -d /run/pixel6a-root.XXXXXXXX)
cleanup() {
    local rc=$?
    if mountpoint -q "$probe"; then
        umount "$probe" || return 1
    fi
    rmdir "$probe" || return 1
    return "$rc"
}
trap cleanup EXIT
# Prevent ext4 journal replay during the marker check.
mount -t ext4 -o ro,noload,nodev,nosuid,noexec "$target" "$probe"
[[ -f $probe/.pixel6a-fedora-root && ! -L $probe/.pixel6a-fedora-root ]] ||
    die 'Userdata does not contain the Fedora installation marker.'
umount "$probe"
rmdir "$probe"
trap - EXIT

blockdev --setrw "$target"
printf 'Verified Fedora userdata on %s.\n' "$target"
