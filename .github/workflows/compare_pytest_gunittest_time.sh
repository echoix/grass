#!/usr/bin/env bash

# Temporary step to compare the time of pytest and of the gunittest runner for
# the same categories. Run from the top of the source tree after the runner
# step downloaded the sample project. Writes a table to the job summary.
#
# Usage: compare_pytest_gunittest_time.sh GUNITTEST_CONFIG

set -u

cfg=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
summary=${GITHUB_STEP_SUMMARY:-/dev/stdout}
export GRASS_TEST_PROJECT="${HOME}/nc_spm_full_v2beta1"
python3 .github/workflows/gunittest_cfg_to_pytest_args.py "$1" > pytest_args_ignore.txt
categories=$(grep -E '^[a-z0-9]+$' .github/workflows/pytest_args_gunittest_sample_data.txt)

{
    echo "| Category | pytest (s) | gunittest runner (s) |"
    echo "| --- | --- | --- |"
} >> "${summary}"
for category in ${categories}; do
    start=${SECONDS}
    pytest -q -ktestsuite '--ignore-glob=**/tests/**' @pytest_args_ignore.txt "${category}" || true
    pytest_time=$((SECONDS - start))
    start=${SECONDS}
    # The runner also runs the .sh tests and the files pytest does not collect.
    (cd "${category}" && grass --tmp-project XY --exec python3 -m grass.gunittest.main \
        --grassdata "${HOME}" --location nc_spm_full_v2beta1 --location-type nc \
        --config "${cfg}" --min-success 0 \
        --output "${RUNNER_TEMP:-/tmp}/compare-${category}") || true
    runner_time=$((SECONDS - start))
    echo "| ${category} | ${pytest_time} | ${runner_time} |" >> "${summary}"
done
