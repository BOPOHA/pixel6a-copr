#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
umask 077
base=/usr/libexec/pixel6a
action=${1:-start}
case "$action" in start|mute) ;; *) exit 2 ;; esac

quiet() {
    test -d /proc/asound/card0 || return 0
    amixer -q -c 0 cset name='PCM Playback Switch' 0
    for prefix in '' 'R '; do
        amixer -q -c 0 cset name="${prefix}Main AMP Enable Switch" 0
    done
    amixer -q -c 0 cset name='PCM Playback Volume' 1
}
if test "$action" = mute; then
    if test -x "$base/audio-state.py" && test ! -e /run/pixel6a-audio-transition; then
        "$base/audio-state.py" save || :
    fi
    touch /run/pixel6a-audio-transition
    runuser -u pixel6a -- env XDG_RUNTIME_DIR=/run/user/1000 wpctl set-mute @DEFAULT_AUDIO_SINK@ 1 || :
    quiet
    exit 0
fi

test -f /.pixel6a-fedora-root
test "$(findmnt -rn -o FSTYPE --target /)" = ext4
grep -aq google,gs101-bluejay /sys/firmware/devicetree/base/compatible
kernel=$(uname -r)
for driver in trusty_core gsa aoc_core snd_soc_cs35l41_spi; do
    test "$(modinfo -F vermagic "$driver" | cut -d ' ' -f 1)" = "$kernel"
done
speaker=$(modinfo -n pixel6a_speaker_node)
speaker=$(readlink -f "$speaker")
case "$speaker" in
    "/usr/lib/modules/$kernel/updates/pixel6a-amplifiers/"*) ;;
    *) printf 'The exact speaker overlay package is required.\n' >&2; exit 2 ;;
esac
test "$(modinfo -F vermagic "$speaker" | cut -d ' ' -f 1)" = "$kernel"
systemctl is-active --quiet pixel6a-cpu-guard.service
rpm -V pixel6a-runtime-modules
for name in pixel6a_gsa_node pixel6a_speaker_dsp; do
    test "$(modinfo -F vermagic "$(modinfo -n "$name")" | cut -d ' ' -f 1)" = "$kernel"
done
exec 9>/run/pixel6a-audio-setup.lock
flock -n 9
touch /run/pixel6a-audio-transition
cleanup() {
    result=$?
    if mountpoint -q /run/pixel6a-calibration-ro; then
        umount /run/pixel6a-calibration-ro
    fi
    if test "$result" != 0; then quiet || :; fi
    exit "$result"
}
trap cleanup EXIT
# The RPM installs the masks before hardware startup.
test "$(readlink /etc/udev/rules.d/90-alsa-restore.rules)" = /dev/null
for unit in alsa-state.service alsa-restore.service alsa-card-wait@.service; do
    test "$(systemctl is-enabled "$unit" || :)" = masked
done
systemctl stop alsa-state.service alsa-restore.service

load_helper() {
    test -d "/sys/module/$1" || modprobe "$1" enable=1
}
modprobe -a trusty-core virtio virtio_ring trusty-virtio trusty-ipc
test -d /sys/module/pixel6a_trusty_node || \
    modprobe pixel6a_trusty_node enable=1 irq=1 virtio=1
test -c /dev/trusty-ipc-dev0
modprobe gsa
test -d /sys/module/pixel6a_aoc_platform || modprobe pixel6a_aoc_platform enable=1
modprobe mailbox_wc
test -d /sys/module/aoc_core || modprobe aoc_core aoc_autoload_firmware=0
load_helper pixel6a_gsa_node
set -- /sys/bus/platform/devices/*pixel6a-aoc-test
test "$#" = 1 && test -L "$1/driver"
aoc=$1
services() { find /sys/bus/aoc/devices -mindepth 1 -maxdepth 1 -type l | wc -l; }
if test "$(services)" = 0; then
    test ! -e /run/pixel6a-aoc-load-attempted
    touch /run/pixel6a-aoc-load-attempted
    test -s /lib/firmware/aoc.bin
    printf 'aoc.bin\n' > "$aoc/firmware"
    for attempt in $(seq 1 30); do
        test "$(services)" = 69 && break
        sleep 0.5
    done
else
    touch /run/pixel6a-aoc-load-attempted
fi
test "$(services)" = 69
modprobe -a snd_soc_core snd_pcm snd_timer snd regmap_spi spi_s3c64xx \
    snd_soc_wm_adsp snd_soc_cs35l41 snd_soc_cs35l41_spi aoc_alsa_dev_util aoc_alsa_dev
test -d /sys/module/pixel6a_speaker_node || modprobe pixel6a_speaker_node enable=1
for attempt in $(seq 1 30); do
    if grep -qs '^00-03: EP2 playback' /proc/asound/pcm; then break; fi
    sleep 0.5
done
grep -q Pixel6a-AOC /proc/asound/cards
quiet
grep -q '^00-03: EP2 playback' /proc/asound/pcm
grep -q '^00-02: EP1 capture' /proc/asound/pcm
test "$(find /sys/bus/spi/drivers/cs35l41 -maxdepth 1 -type l -name 'spi*' | wc -l)" = 2
if test ! -f /run/pixel6a-speaker-calibration-ready; then
    for prefix in '' 'R '; do
        amixer -q -c 0 cset name="${prefix}DSP1 Firmware" Protection
        amixer -q -c 0 cset name="${prefix}DSP1 Preload Switch" 1
    done
    load_helper pixel6a_speaker_dsp
    install -d /run/pixel6a-calibration-ro
    mount -t ext4 -o ro,noload,nodev,nosuid,noexec \
        /dev/disk/by-partlabel/persist /run/pixel6a-calibration-ro
    python3 "$base/apply-speaker-calibration.py" \
        /run/pixel6a-calibration-ro/audio/speaker.cal
    umount /run/pixel6a-calibration-ro
    rmmod pixel6a_speaker_dsp
fi
test "$(cat /run/pixel6a-speaker-calibration-ready)" = verified
udevadm settle --timeout=10
quiet
systemctl is-active --quiet sshd.service
systemctl is-active --quiet pixel6a-cpu-guard.service
printf 'Protected audio hardware is ready. Amplifiers stay off during driver startup.\n'
