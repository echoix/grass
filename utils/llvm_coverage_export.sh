#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later
#
# Merge the raw profiles of a Clang build instrumented with
# -fprofile-instr-generate -fcoverage-mapping and export the C and C++
# coverage as an lcov file.
#
# Set LLVM_PROFILE_DIR to PROFILE_DIR when building, and leave LLVM_PROFILE_FILE
# unset, so that each program writes its own profile files.
#
# Usage: llvm_coverage_export.sh PROFILE_DIR INSTALL_DIR OUTPUT_FILE

set -euo pipefail

profile_dir=$1
install_dir=$2
output=$3

# Each binary is read against its own profiles only. llvm-cov matches records by
# function name and control flow, and every tool has a main(), so with one
# merged profile a tool which never ran gets the counts of another tool.
# Profiles carry no binary ID on macOS, so such profiles are merged and used for
# every binary there, which can overstate the coverage.
work_dir=$(mktemp -d)
trap 'rm -rf "${work_dir}"' EXIT

# Group the raw profiles by the binary ID of the binary which wrote them. A
# profile cut short by a killed process is skipped.
while IFS= read -r -d '' profile; do
    id=$(llvm-profdata show --binary-ids "${profile}" |
        sed -n '/^Binary IDs:/{n;p;}') || continue
    echo "${profile}" >> "${work_dir}/${id:-no-id}.list"
done < <(find "${profile_dir}" -name '*.profraw' -print0)

if ! compgen -G "${work_dir}/*.list" > /dev/null; then
    echo "No usable profiles in ${profile_dir}" >&2
    exit 1
fi

merge() {
    llvm-profdata merge -sparse -failure-mode=all -f "$1" -o "$2"
}

: > "${work_dir}/empty.proftext"
llvm-profdata merge "${work_dir}/empty.proftext" -o "${work_dir}/empty.profdata"
if [[ -f "${work_dir}/no-id.list" ]]; then
    merge "${work_dir}/no-id.list" "${work_dir}/no-id.profdata"
fi

# Leave out system and Conda headers, and the copies and generated files in
# build directories.
export_coverage() {
    llvm-cov export -format=lcov -instr-profile="$2" \
        -ignore-filename-regex='^/(opt|usr)/|/(conda-|miniconda|micromamba)|/(bin|dist|OBJ)\.[^/]+/|/output/lib/[^/]+/include/' \
        "$1"
}

# Scripts are executable too, so keep only the ELF and Mach-O files.
while IFS= read -r -d '' file; do
    case "$(head -c 4 "${file}" | od -An -tx1 | tr -d ' \n')" in
    7f454c46 | cffaedfe | cafebabe) ;;
    *) continue ;;
    esac
    # macOS has no readelf.
    id=$(readelf -n "${file}" 2> /dev/null | awk '/Build ID:/ {print $3}') || id=
    if [[ -n "${id}" && -f "${work_dir}/${id}.list" ]]; then
        merge "${work_dir}/${id}.list" "${work_dir}/${id}.profdata"
        export_coverage "${file}" "${work_dir}/${id}.profdata"
    elif [[ -z "${id}" && -f "${work_dir}/no-id.profdata" ]]; then
        export_coverage "${file}" "${work_dir}/no-id.profdata"
        # llvm-cov leaves out functions without a matching record. The empty
        # profile adds them as not covered.
        export_coverage "${file}" "${work_dir}/empty.profdata"
    else
        export_coverage "${file}" "${work_dir}/empty.profdata"
    fi
done < <(find "${install_dir}" -type f \( -perm -u+x -o -name '*.so*' -o -name '*.dylib' \) -print0) > "${output}"
