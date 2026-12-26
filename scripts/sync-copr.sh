#!/usr/bin/bash
# SPDX-License-Identifier: MIT
# Maintainer: Anatolii Vorona <vorona.tolik@gmail.com>
set -euo pipefail

project=${1:-vorona/pixel6a-copr}
ref=${2:-main}
url=${3:-https://github.com/BOPOHA/pixel6a-copr.git}
copr=${4:-copr-cli}
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd -- "$repo"
shopt -s nullglob
specs=(drivers/*/*.spec)
(( ${#specs[@]} > 0 )) ||
    { printf 'No driver specs were found.\n' >&2; exit 2; }
for spec in "${specs[@]}"; do
    name=${spec##*/}
    name=${name%.spec}
    directory=${spec%/*}
    [[ $directory == "drivers/$name" ]]
    [[ $(awk '/^Name:/ { print $2 }' "$spec") == "$name" ]]
done
existing_text=$("$copr" list-package-names "$project")
mapfile -t existing <<< "$existing_text"
for spec in "${specs[@]}"; do
    name=${spec##*/}
    name=${name%.spec}
    action=add-package-scm
    for current in "${existing[@]}"; do
        [[ $current != "$name" ]] || action=edit-package-scm
    done
    printf 'Set COPR source for %s to %s at %s.\n' "$name" "${spec%/*}" "$ref"
    "$copr" "$action" "$project" --name "$name" \
        --clone-url "$url" --commit "$ref" --subdir "${spec%/*}" \
        --spec "${spec##*/}" --method make_srpm --webhook-rebuild off
done
