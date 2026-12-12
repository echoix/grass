# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test direction selection of r.fill.dir"""

import numpy as np
import pytest

FLAT_LINKS = [
    [6, 6, 1, 6, 6],
    [0, 1, 1, 1, 0],
]
EQUAL_STEEPEST_DROPS = [
    [9, 9, 4, 9, 9],
    [0, 4, 5, 4, 0],
]


@pytest.mark.parametrize("top_rows", [FLAT_LINKS, EQUAL_STEEPEST_DROPS])
def test_links_to_north_west_and_east(session_tools, top_rows):
    """A cell with links to N, W and E drains to one of them

    The cell at row 1, column 2 has three candidate links, to its N, W and E
    neighbours, either as flat links or as equal steepest drops. The
    direction must be one of them, not any other.
    """
    dem = np.array([*top_rows, *[[9] * 5] * 3], dtype=float)
    session_tools.g_region(e=5)
    _, direction = session_tools.r_fill_dir(
        input=dem, output=np.ndarray, direction=np.ndarray
    )
    # Directions are in degrees counterclockwise from east, so 90 is north,
    # 180 is west, and 360 is east.
    assert direction[1, 2] in {90, 180, 360}
