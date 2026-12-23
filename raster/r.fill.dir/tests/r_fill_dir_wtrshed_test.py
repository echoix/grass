# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the watershed pass of r.fill.dir on a region with few rows"""

import numpy as np


def test_four_row_region(session_tools):
    """A pit in a region with four rows has to be filled without a file error"""
    elevation = np.array(
        [
            [5, 5, 5, 5, 5, 5],
            [5, 1, 1, 4, 4, 3],
            [5, 4, 2, 4, 4, 5],
            [5, 5, 5, 5, 5, 5],
        ],
        dtype=float,
    )
    session_tools.g_region(n=4, s=0, w=0, e=6, res=1)

    filled, _direction = session_tools.r_fill_dir(
        input=elevation, output=np.array, direction=np.array
    )

    expected = elevation.copy()
    expected[1:3, 1:3] = 4
    np.testing.assert_array_equal(filled, expected)
