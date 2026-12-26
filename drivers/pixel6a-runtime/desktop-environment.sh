#!/usr/bin/bash
# SPDX-License-Identifier: MIT
# Read validated settings without shell evaluation.
session_environment=$(/usr/libexec/pixel6a/session.py environment) || return 1
while IFS='=' read -r name value; do
    export "$name=$value"
done <<< "$session_environment"
unset session_environment name value
