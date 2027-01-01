#!/usr/bin/env bash

# fail on non-zero return code from a subprocess
set -e

SAMPLE_DATA_URL=${SAMPLE_DATA_URL:-"https://grass.osgeo.org/sampledata/north_carolina/nc_spm_full_v2beta1.tar.gz"}

# Skip the download if an earlier step already extracted the project.
if [ ! -d "$HOME/nc_spm_full_v2beta1" ]; then
    grass --tmp-project XY --exec \
        g.download.project url=$SAMPLE_DATA_URL path=$HOME
fi
