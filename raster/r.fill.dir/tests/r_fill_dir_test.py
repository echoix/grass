# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test r.fill.dir"""

import numpy as np


def test_areas_after_last_unresolved_cell(session_tools):
    """Only the cells of the unresolved area may be marked in the areas map

    When writing that map, dopolys() read past the end of its list of
    unresolved cells, so rows after the last one could get stray entries or
    the tool could crash.
    """
    elevation = np.array(
        [
            [4, 4, 4, 5, 5, 2, 2, 2],
            [0, 4, 0, 5, 1, 0, 5, 2],
            [3, 5, 2, 2, 0, 5, 0, 1],
            [3, 1, 4, 4, 4, 5, 3, 4],
            [2, 1, 0, 0, 5, 3, 0, 5],
            [0, 5, 1, 1, 2, 2, 3, 0],
        ],
        dtype=float,
    )
    session_tools.g_region(n=6, s=0, w=0, e=8, res=1)

    _filled, _direction, areas = session_tools.r_fill_dir(
        input=elevation, output=np.array, direction=np.array, areas=np.array
    )

    expected = np.full((6, 8), -1)
    expected[[1, 1, 2], [4, 5, 4]] = 1
    np.testing.assert_array_equal(areas, expected)
