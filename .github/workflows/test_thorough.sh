#!/usr/bin/env bash

# fail on non-zero return code from a subprocess
set -e

"$(dirname "$0")/download_sample_project.sh"

grass --tmp-project XY --exec \
    python3 -m grass.gunittest.main \
    --grassdata $HOME --location nc_spm_full_v2beta1 --location-type nc \
    --min-success 100 --random-order $@
