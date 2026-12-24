#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later
#
# Merge the raw profiles of a Clang build instrumented with
# -fprofile-instr-generate -fcoverage-mapping and export the C and C++
# coverage as an lcov file.
#
# Usage: llvm_coverage_export.sh PROFILE_DIR INSTALL_DIR OUTPUT_FILE

set -euo pipefail

profile_dir=$1
install_dir=$2
output=$3

# Each binary is read against its own profiles only. llvm-cov matches records by
# function name and control flow, and every tool has a main(), so with one
# merged profile a tool which never ran gets the counts of another tool.
work_dir=$(mktemp -d)
trap 'rm -rf "${work_dir}"' EXIT

# Group the raw profiles by the build ID of the binary which wrote them. A
# profile cut short by a killed process is skipped.
for profile in "${profile_dir}"/*.profraw; do
    id=$(llvm-profdata show --binary-ids "${profile}" |
        sed -n '/^Binary IDs:/{n;p;}') || continue
    echo "${profile}" >> "${work_dir}/${id}.list"
done

# A binary without profiles is reported as not covered using an empty profile.
: > "${work_dir}/empty.proftext"
llvm-profdata merge "${work_dir}/empty.proftext" -o "${work_dir}/empty.profdata"

# Scripts are executable too, so keep only the ELF files.
while IFS= read -r -d '' file; do
    if [[ "$(head -c 4 "${file}" | tr -d '\0')" != $'\x7fELF' ]]; then
        continue
    fi
    id=$(readelf -n "${file}" | awk '/Build ID:/ {print $3}')
    data="${work_dir}/empty.profdata"
    if [[ -n "${id}" && -f "${work_dir}/${id}.list" ]]; then
        data="${work_dir}/${id}.profdata"
        llvm-profdata merge -sparse -failure-mode=all \
            -f "${work_dir}/${id}.list" -o "${data}"
    fi
    # Leave out system headers and the copies and generated files in build
    # directories.
    llvm-cov export -format=lcov -instr-profile="${data}" \
        -ignore-filename-regex='^/usr/|/(dist|OBJ)\.[^/]+/' "${file}"
done < <(find "${install_dir}" -type f \( -perm -u+x -o -name '*.so*' \) -print0) > "${output}"
