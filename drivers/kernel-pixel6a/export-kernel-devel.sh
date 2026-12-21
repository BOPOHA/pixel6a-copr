#!/usr/bin/bash
# SPDX-License-Identifier: MIT
set -euo pipefail

source_tree=${1:?Set the completed kernel build directory.}
destination=${2:?Set the development package directory.}
kernel_release=${3:?Set the exact kernel release.}
source_tree=$(realpath -- "$source_tree")
[[ $(cat "$source_tree/include/config/kernel.release") == "$kernel_release" ]]
[[ $kernel_release == 7.3.0-pixel6a.*.aarch64 ]]
local_version=${kernel_release#7.3.0-pixel6a}
[[ ! -e $destination ]]
mkdir -p -- "$destination/arch/arm64"
destination=$(realpath -- "$destination")

# Copy the completed configuration and generated module build files.
cp -a -- "$source_tree/include" "$source_tree/scripts" "$destination/"
cp -a -- "$source_tree/arch/arm64/include" "$source_tree/arch/arm64/tools" \
    "$source_tree/arch/arm64/Makefile" "$destination/arch/arm64/"
cp -a -- "$source_tree/.config" "$source_tree/Module.symvers" \
    "$source_tree/System.map" "$source_tree/Kbuild" "$destination/"

# Keep configuration dependencies for Kbuild configuration checks.
(
    cd -- "$source_tree"
    find . -type f -name 'Kconfig*' -exec cp -a --parents -t "$destination" -- {} +
)

# Keep the same release when an external module uses the default command.
printf 'override LOCALVERSION := %s\nexport LOCALVERSION\n' "$local_version" > "$destination/Makefile"
cat "$source_tree/Makefile" >> "$destination/Makefile"
test -s "$destination/Module.symvers"
test -s "$destination/include/generated/autoconf.h"
test -s "$destination/include/generated/utsrelease.h"
test -x "$destination/scripts/mod/modpost"
test -s "$destination/scripts/module.lds"
printf 'Exported module build files for %s.\n' "$kernel_release"
