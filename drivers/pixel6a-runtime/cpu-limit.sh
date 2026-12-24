#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
test -f /.pixel6a-fedora-root
for name in policy6 policy4 policy0; do
    policy=/sys/devices/system/cpu/cpufreq/$name
    test -d "$policy" || continue
    cat "$policy/cpuinfo_min_freq" > "$policy/scaling_min_freq"
    cat "$policy/cpuinfo_min_freq" > "$policy/scaling_max_freq"
    printf 'powersave\n' > "$policy/scaling_governor"
done
for device in /sys/class/thermal/cooling_device*; do
    case "$(cat "$device/type")" in cpufreq-cpu0|cpufreq-cpu4|cpufreq-cpu6) ;;
        *) continue ;;
    esac
    cat "$device/max_state" > "$device/cur_state"
done
