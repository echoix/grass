#!/usr/bin/env bash
# Merge the raw profiles of a Clang build instrumented with
# -fprofile-instr-generate -fcoverage-mapping and export the C and C++
# coverage as an lcov file.
#
# Usage: llvm_coverage_export.sh PROFILE_DIR INSTALL_DIR OUTPUT_FILE

set -euo pipefail

profile_dir=$1
install_dir=$2
output=$3

llvm-profdata merge -sparse "${profile_dir}"/*.profraw -o "${profile_dir}/merged.profdata"

# llvm-cov needs every instrumented binary and library. Scripts are
# executable too, so keep only the ELF files.
objects=()
while IFS= read -r -d '' file; do
    if [[ "$(head -c 4 "${file}" | tr -d '\0')" == $'\x7fELF' ]]; then
        objects+=(-object "${file}")
    fi
done < <(find "${install_dir}" -type f \( -perm -u+x -o -name '*.so*' \) -print0)

# llvm-cov silently leaves out functions for which the profile holds no matching
# record, such as main() of a tool which did not run, because every tool has a
# function of that name. A second export with an empty profile adds them as not
# covered.
: > "${profile_dir}/empty.proftext"
llvm-profdata merge "${profile_dir}/empty.proftext" -o "${profile_dir}/empty.profdata"

# Leave out system headers and the copies and generated files in build directories.
for profile in merged empty; do
    llvm-cov export -format=lcov -instr-profile="${profile_dir}/${profile}.profdata" \
        -ignore-filename-regex='^/usr/|/(dist|OBJ)\.[^/]+/' "${objects[@]}"
done > "${output}"
