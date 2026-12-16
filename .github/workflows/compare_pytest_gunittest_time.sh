#!/usr/bin/env bash

# Temporary step to compare the time and the results of pytest and of the
# gunittest runner for the same categories. Run from the top of the source tree
# after the sample project was extracted. Prints the results of pytest for each
# test and a table of the tests per file for both, and writes the table of
# times to the job summary.
#
# Usage: compare_pytest_gunittest_time.sh GUNITTEST_CONFIG

set -u

cfg=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
summary=${GITHUB_STEP_SUMMARY:-/dev/stdout}
file_summary=""
export GRASS_TEST_PROJECT="${HOME}/nc_spm_full_v2beta1"
python3 .github/workflows/gunittest_cfg_to_pytest_args.py "$1" > pytest_args_ignore.txt
categories=$(grep -E '^[a-z0-9]+$' .github/workflows/pytest_args_gunittest_sample_data.txt)

{
    echo "| Category | pytest (s) | gunittest runner (s) |"
    echo "| --- | --- | --- |"
} >> "${summary}"
for category in ${categories}; do
    start=${SECONDS}
    pytest -v -ktestsuite '--ignore-glob=**/tests/**' @pytest_args_ignore.txt \
        --junitxml="${RUNNER_TEMP:-/tmp}/compare-${category}.xml" "${category}" || true
    pytest_time=$((SECONDS - start))
    start=${SECONDS}
    # The runner runs in the directory of the category, so the paths of the
    # excluded files in the configuration are made relative to it.
    category_cfg="${RUNNER_TEMP:-/tmp}/compare-${category}.cfg"
    sed -E "s#^([[:space:]]+)${category}/#\1#" "${cfg}" > "${category_cfg}"
    # The runner also runs the .sh tests and the files pytest does not collect.
    (cd "${category}" && grass --tmp-project XY --exec python3 -m grass.gunittest.main \
        --grassdata "${HOME}" --location nc_spm_full_v2beta1 --location-type nc \
        --config "${category_cfg}" --min-success 0 \
        --output "${RUNNER_TEMP:-/tmp}/compare-${category}") || true
    runner_time=$((SECONDS - start))
    echo "| ${category} | ${pytest_time} | ${runner_time} |" >> "${summary}"
    echo "Results of the files of ${category} with pytest and with the runner:"
    python3 .github/workflows/compare_pytest_gunittest_results.py \
        "${RUNNER_TEMP:-/tmp}/compare-${category}.xml" "${RUNNER_TEMP:-/tmp}/compare-${category}" \
        > "${RUNNER_TEMP:-/tmp}/compare-${category}.md" || true
    cat "${RUNNER_TEMP:-/tmp}/compare-${category}.md"
    file_summary="${file_summary}
${category}: $(tail -n 1 "${RUNNER_TEMP:-/tmp}/compare-${category}.md")"
done
{
    echo
    echo "Files with a different number of tests, skipped or failed in pytest and the runner:"
    echo "${file_summary}"
} >> "${summary}"
