#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail

spec=${1:?Set the package spec.}
sources=${2:?Set the RPM source directory.}
temporary=${3:?Set the RPM temporary directory.}
spec_dir=$(cd -- "$(dirname -- "$spec")" && pwd)
mkdir -p -- "$sources" "$temporary"
rpmspec -P "$spec" > "$temporary/spec.txt"
while read -r name; do
    case $name in
        https://*|http://*) continue ;;
        ''|*/*|..|.) printf 'Use a local source file name.\n' >&2; exit 2 ;;
    esac
    install -m 0644 "$spec_dir/$name" "$sources/$name"
done < <(awk '/^(Source|Patch)[0-9]*:/ { print $2 }' "$temporary/spec.txt")
printf 'Prepared the sources for %s.\n' "$(basename -- "$spec")"
