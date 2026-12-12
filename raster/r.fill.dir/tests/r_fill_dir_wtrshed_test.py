# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the watershed pass of r.fill.dir on a region with few rows"""

import numpy as np

# Valid values of the direction raster, in degrees.
DIRECTIONS = {45, 90, 135, 180, 225, 270, 315, 360}


def test_four_row_region(session_tools):
    """A region with four rows has to be processed without a file error

    The tool always runs the watershed pass (unless -f is used). Its upward
    pass used to seek before the start of the temporary file for regions with
    four rows or fewer.
    """
    session_tools.g_region(n=4, s=0, w=0, e=9, res=1)
    elevation = np.array(
        [
            [1, 2, 3, 3, 0, 0, 3, 3, 0],
            [1, 3, 1, 1, 3, 1, 1, 2, 2],
            [0, 0, 3, 3, 3, 2, 3, 1, 1],
            [3, 0, 1, 0, 1, 3, 0, 1, 1],
        ],
        dtype=np.float64,
    )

    filled, direction = session_tools.r_fill_dir(
        input=elevation, output=np.array, direction=np.array
    )

    assert filled.shape == direction.shape == elevation.shape
    assert (filled >= elevation).all()
    assert set(direction.ravel().tolist()) <= DIRECTIONS
