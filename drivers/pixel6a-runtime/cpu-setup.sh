#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
test -f /.pixel6a-fedora-root
case "$(uname -r)" in
    7.3.0-pixel6a.35.fc45.aarch64|7.3.0-pixel6a.36.fc45.aarch64|7.3.0-pixel6a.37.fc45.aarch64|7.3.0-pixel6a.38.fc45.aarch64|7.3.0-pixel6a.40.fc45.aarch64|7.3.0-pixel6a.50.fc45.aarch64|7.3.0-pixel6a.51.fc45.aarch64) ;;
    *) exit 2 ;;
esac
grep -aq google,gs101-bluejay /sys/firmware/devicetree/base/compatible
rpm -V pixel6a-runtime-modules
helper=$(modinfo -n pixel6a_thermal_node)
test "$(modinfo -F vermagic "$helper" | cut -d ' ' -f 1)" = "$(uname -r)"
modprobe gs101-acpm-tmu
test -d /sys/module/pixel6a_thermal_node || insmod "$helper" enable=1
zones=0
for zone in /sys/class/thermal/thermal_zone*; do
    case "$(cat "$zone/type")" in
        gs101-big|gs101-mid) passive=90000 ;;
        gs101-little) passive=95000 ;;
        *) continue ;;
    esac
    zones=$((zones + 1))
    test "$(cat "$zone/mode")" = enabled
    temperature=$(cat "$zone/temp")
    test "$temperature" -ge 0 && test "$temperature" -lt 60000
    found=0
    for trip in "$zone"/trip_point_*_type; do
        case "$(cat "$trip")" in
            passive) test "$(cat "${trip%_type}_temp")" = "$passive"; found=$((found + 1)) ;;
            hot) test "$(cat "${trip%_type}_temp")" = 115000; found=$((found + 1)) ;;
            critical) case "$(uname -r)" in 7.3.0-pixel6a.37.fc45.aarch64|7.3.0-pixel6a.38.fc45.aarch64|7.3.0-pixel6a.40.fc45.aarch64|7.3.0-pixel6a.50.fc45.aarch64|7.3.0-pixel6a.51.fc45.aarch64) ;; *) exit 2 ;; esac
                test "$(cat "${trip%_type}_temp")" = 115000; found=$((found + 1)) ;;
        esac
    done
    expected=2
    case "$(uname -r)" in 7.3.0-pixel6a.37.fc45.aarch64|7.3.0-pixel6a.38.fc45.aarch64|7.3.0-pixel6a.40.fc45.aarch64|7.3.0-pixel6a.50.fc45.aarch64|7.3.0-pixel6a.51.fc45.aarch64) expected=3 ;; esac
    test "$found" = "$expected"
done
test "$zones" = 3
modprobe cpufreq_dt
policies=0
for policy in /sys/devices/system/cpu/cpufreq/policy*; do
    policies=$((policies + 1))
    test "$(cat "$policy/scaling_driver")" = cpufreq-dt
    minimum=$(cat "$policy/cpuinfo_min_freq")
    printf 'powersave\n' > "$policy/scaling_governor"
    printf '%s\n' "$minimum" > "$policy/scaling_min_freq"
    printf '%s\n' "$minimum" > "$policy/scaling_max_freq"
done
test "$policies" = 3
cooling=0
for zone in /sys/class/thermal/thermal_zone*; do
    case "$(cat "$zone/type")" in
        gs101-big) cpu=6 ;;
        gs101-mid) cpu=4 ;;
        gs101-little) cpu=0 ;;
        *) continue ;;
    esac
    for device in "$zone"/cdev[0-9]*; do
        test -L "$device" || continue
        test "$(cat "$device/type")" = "cpufreq-cpu$cpu"
        limit=$(cat "$device/max_state")
        test "$limit" -gt 0
        printf '%s\n' "$limit" > "$device/cur_state"
        test "$(cat "$device/cur_state")" = "$limit"
        cooling=$((cooling + 1))
    done
done
test "$cooling" = 3
for policy in /sys/devices/system/cpu/cpufreq/policy*; do
    test "$(cat "$policy/scaling_max_freq")" = "$(cat "$policy/cpuinfo_min_freq")"
    test "$(cat "$policy/scaling_cur_freq")" = "$(cat "$policy/cpuinfo_min_freq")"
done
for unit in sshd.service; do systemctl is-active --quiet "$unit"; done
printf 'Three CPU policies and cooling maps are ready at minimum frequency.\n'
