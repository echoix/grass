# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the watershed step of r.fill.dir"""

import numpy as np


def test_pit_reaching_second_to_last_row_is_filled(session_tools):
    """A pit must be filled up to its pour point, here 9

    The watershed of the pit extends to the second-to-last row of the region,
    which the watershed step has to include.
    """
    elevation = np.array(
        [
            [9, 9, 9, 9, 9],
            [9, 9, 9, 9, 9],
            [9, 8, 8, 8, 9],
            [9, 1, 1, 8, 9],
            [9, 5, 6, 8, 9],
            [9, 9, 9, 9, 9],
        ],
        dtype=float,
    )
    session_tools.g_region(n=6, s=0, w=0, e=5, res=1)

    filled, _direction = session_tools.r_fill_dir(
        input=elevation, output=np.array, direction=np.array
    )

    np.testing.assert_array_equal(filled[1:-1, 1:-1], 9)
