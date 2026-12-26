#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail
umask 077

output=${1:-out/native-vendor-source.tar.xz}
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$repo"
archive=build/linux-7.3.tar.xz
printf '%s  %s\n' 87363c24f10e06321eb362765521094e94471f6bff8bce2d6b3e40f39f004953 "$archive" |
    sha256sum --check
mkdir -p out
work=$(mktemp -d "$repo/out/.vendor-source.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
rpmspec --target aarch64 --define 'dist .fc45' -P drivers/pixel6a-wifi-vendor/pixel6a-wifi-vendor.spec > "$work/spec.txt"
kver=$(awk '/^BuildRequires:[[:space:]]+kernel-pixel6a-devel-uname-r = / { print $4 }' "$work/spec.txt")
[[ $kver =~ ^7\.3\.0-pixel6a\.fc45\.aarch64$ ]]
tar -xJf "$archive" -C "$work" linux-7.3/COPYING \
    linux-7.3/drivers/pci/controller/dwc/pcie-designware.h \
    linux-7.3/drivers/pci/pci.h
while read -r patch_name; do
    [[ $patch_name == *.patch && $patch_name != */* ]]
    patch --batch --fuzz=0 -p1 -d "$work/linux-7.3" -i "$repo/drivers/pixel6a-wifi-vendor/$patch_name" > "$work/patch.log"
done < <(awk '/^Patch[0-9]+:/ { print $2 }' "$work/spec.txt")
mv "$work/linux-7.3" "$work/source"
cp "$work/spec.txt" "$work/source/pixel6a-wifi-vendor.spec.txt"
printf 'source_commit=%s\nkernel_release=%s\n' "$(git rev-parse HEAD)" \
    "$kver" > "$work/source/build-info"
(
    cd "$work/source"
    find . -type f ! -name SHA256SUMS -print0 | sort -z |
        xargs -0 sha256sum > SHA256SUMS
)
mkdir -p -- "$(dirname -- "$output")"
tar -cJf "$output.tmp" -C "$work" source
mv -- "$output.tmp" "$output"
sha256sum "$output"
printf 'Prepared vendor modules from the RPM Patch sources.\n'
