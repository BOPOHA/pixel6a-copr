#!/usr/bin/bash
set -euo pipefail
umask 077

output=${1:-out/native-wifi-source.tar.xz}
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$repo"
archive=build/linux-7.3.tar.xz
spec=packaging/pixel6a-wifi.spec
driver_dir=drivers/net/wireless/broadcom/brcm80211
[[ -f $archive ]]
printf '%s  %s\n' 87363c24f10e06321eb362765521094e94471f6bff8bce2d6b3e40f39f004953 "$archive" |
    sha256sum --check
mkdir -p out
work=$(mktemp -d "$repo/out/.native-source.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
rpmspec -P "$spec" > "$work/spec.txt"
grep -q '^Name: *pixel6a-wifi$' "$work/spec.txt"
tar -xJf "$archive" -C "$work" "linux-7.3/$driver_dir" linux-7.3/COPYING
while read -r patch_name; do
    [[ $patch_name == *.patch && $patch_name != */* ]]
    patch --batch --fuzz=0 -p1 -d "$work/linux-7.3" -i "$repo/patches/$patch_name"
done < <(awk '/^Patch[0-9]+:/ { print $2 }' "$work/spec.txt")
mkdir "$work/source"
mv "$work/linux-7.3/drivers" "$work/linux-7.3/COPYING" "$work/source/"
mkdir "$work/source/tests"
cp tests/test-wifi-windows.py tests/test-wifi-msgbuf.py tests/test-wifi-join.py \
    tests/test-wifi-dma.py "$work/source/tests/"
cp "$work/spec.txt" "$work/source/pixel6a-wifi.spec.txt"
printf 'source_commit=%s\nkernel_release=%s\n' "$(git rev-parse HEAD)" \
    7.3.0-pixel6a.31.fc45.aarch64 > "$work/source/build-info"
(
    cd "$work/source"
    find . -type f ! -name SHA256SUMS -print0 | sort -z |
        xargs -0 sha256sum > SHA256SUMS
)
mkdir -p -- "$(dirname -- "$output")"
tar -cJf "$output.tmp" -C "$work" source
mv -- "$output.tmp" "$output"
sha256sum "$output"
printf 'Prepared native Wi-Fi source from the RPM Patch sources.\n'
