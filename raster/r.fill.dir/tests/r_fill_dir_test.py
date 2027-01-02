# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test r.fill.dir"""

import numpy as np


def test_second_row_direction_is_resolved(session_tools):
    """Flow direction of a cell in the second row is resolved in the upward pass.

    The cell in the second row and the third column has a single outlet, the
    cell of the same height below and to the left. Such a direction is selected
    only by the upward pass of resolving ambiguous directions, so it must not
    be left unset (NULL).
    """
    elevation = np.array(
        [
            [5, 7, 8, 6, 6],
            [6, 6, 5, 7, 8],
            [6, 5, 7, 8, 8],
            [5, 8, 7, 6, 5],
            [7, 5, 7, 6, 8],
        ],
        dtype=np.int32,
    )
    session_tools.g_region(s=0, n=5, w=0, e=5, res=1)

    _, direction = session_tools.r_fill_dir(
        input=elevation, output=np.array, direction=np.array
    )

    assert np.isin(direction, [45, 90, 135, 180, 225, 270, 315, 360]).all()
    # The only outlet is to the southwest.
    assert direction[1, 2] == 225
