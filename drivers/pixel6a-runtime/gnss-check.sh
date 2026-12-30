#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail

options=(receive=1)
case $#:$* in
    0:) ;;
    1:--startup) options=(synchronize=1 query_version=1) ;;
    *) printf 'Usage: gnss-check.sh [--startup]\n' >&2; exit 2 ;;
esac

test -f /.pixel6a-fedora-root
kver=7.3.0-pixel6a.fc45.aarch64
test "$(uname -r)" = "$kver"
grep -zqx 'google,gs101-bluejay' /sys/firmware/devicetree/base/compatible
/usr/libexec/pixel6a/running-kernel.py
exec 9>/run/pixel6a-gnss-check.lock
flock -n 9
if grep -Eq '^pixel6a_gnss(_node)? ' /proc/modules; then
    printf 'Remove manual GNSS modules before the startup check.\n' >&2
    exit 1
fi

supply_paths=()
supply_states=()
declare -A supply_names=()
for path in /sys/class/regulator/regulator.*; do
    name=$(< "$path/name")
    case "$name" in
        vdd_gnss|vdd_gnss_rf|vdd_gnss_aux)
            [[ -z ${supply_names[$name]:-} ]] || exit 1
            supply_names[$name]=1
            supply_paths+=("$path/state")
            supply_states+=("$(< "$path/state")")
            ;;
    esac
done
[[ ${#supply_paths[@]} == 3 ]]

cleanup() {
    local rc=$? index path
    trap - EXIT
    for module in pixel6a_gnss pixel6a_gnss_node; do
        if [[ -d /sys/module/$module ]]; then
            if ! timeout --kill-after=5 20 rmmod "$module"; then
                printf 'Cannot remove %s after the GNSS check.\n' "$module" >&2
                exit 1
            fi
        fi
    done
    for path in usi@109400c0 usi@109400c0/i2c@10940000 usi@109400c0/serial@10940000 usi@109400c0/spi@10940000; do
        if [[ $(tr -d '\000' < "/sys/firmware/devicetree/base/soc@0/$path/status") != disabled ]]; then
            printf 'GNSS controller state was not restored: %s.\n' "$path" >&2
            rc=1
        fi
    done
    for index in "${!supply_paths[@]}"; do
        if [[ $(< "${supply_paths[$index]}") != "${supply_states[$index]}" ]]; then
            printf 'GNSS supply state was not restored: %s.\n' "${supply_paths[$index]}" >&2
            rc=1
        fi
    done
    if [[ $rc == 0 ]]; then
        for unit in sshd.service pixel6a-cpu-guard.service; do
            systemctl is-active --quiet "$unit" || rc=1
        done
    fi
    if [[ $rc == 0 ]]; then
        printf 'GNSS wake and SSI header checks passed. GPIO and supply state were restored.\n'
    fi
    exit "$rc"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

for module in pixel6a_gnss_node pixel6a_gnss; do
    path=$(modinfo -n "$module")
    case "$path" in */modules/"$kver"/updates/pixel6a-gnss/"$module".ko*) ;; *) exit 1 ;; esac
    [[ $(modinfo -F vermagic "$path" | cut -d' ' -f1) == "$kver" ]]
done
timeout --kill-after=5 20 modprobe pixel6a_gnss_node enable=1
timeout --kill-after=5 20 modprobe pixel6a_gnss enable=1 wake=1 "${options[@]}"
parameters=/sys/module/pixel6a_gnss/parameters
for field in handshake transport restored; do
    [[ $(< "$parameters/$field") == Y ]]
done
if [[ ${options[0]} == synchronize=1 ]]; then
    for field in sync_response version_response; do
        [[ $(< "$parameters/$field") == Y ]]
    done
    [[ $(< "$parameters/asic_version") == 1198956556 ]]
    [[ $(< "$parameters/rom_version") == 104610565 ]]
    [[ $(< "$parameters/patch_version") == 0 ]]
    printf 'GNSS startup and version pass: ASIC 0x4776a00c, ROM 0x063c3b05, patch 0.\n'
fi
status=$(< "$parameters/status")
announced=$(< "$parameters/announced")
received=$(< "$parameters/received")
[[ $status =~ ^[0-9]+$ && $announced =~ ^[0-9]+$ && $received =~ ^[0-9]+$ ]]
printf 'GNSS SSI status=%s announced=%s received=%s.\n' "$status" "$announced" "$received"
