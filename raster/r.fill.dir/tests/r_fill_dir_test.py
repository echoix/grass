# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of r.fill.dir"""

import numpy as np
import pytest

# Small DEMs with many flat areas whose flow direction is not defined by the
# local neighborhood alone. These are the areas that r.fill.dir resolves in a
# separate step.
DEM_8X22 = [
    [2, 3, 2, 5, 0, 5, 1, 4, 1, 2, 5, 4, 2, 4, 1, 3, 4, 0, 0, 1, 3, 5],
    [3, 1, 4, 1, 1, 3, 1, 5, 3, 3, 3, 0, 4, 5, 3, 1, 0, 5, 3, 1, 0, 4],
    [1, 1, 5, 3, 2, 4, 1, 0, 5, 3, 3, 5, 1, 0, 2, 3, 3, 5, 0, 0, 5, 5],
    [5, 2, 1, 2, 0, 5, 5, 5, 4, 4, 4, 4, 0, 1, 5, 1, 1, 4, 4, 3, 5, 3],
    [1, 3, 5, 2, 2, 1, 1, 2, 4, 5, 3, 0, 2, 5, 0, 5, 5, 1, 4, 3, 0, 2],
    [3, 1, 2, 1, 3, 4, 1, 1, 2, 2, 3, 4, 5, 4, 3, 2, 1, 3, 5, 0, 0, 0],
    [0, 5, 2, 4, 2, 3, 4, 5, 1, 3, 2, 5, 4, 3, 1, 5, 4, 2, 5, 4, 5, 3],
    [3, 4, 5, 1, 2, 0, 5, 0, 5, 3, 0, 1, 1, 3, 1, 5, 3, 3, 5, 3, 5, 3],
]

DEM_6X22 = [
    [1, 2, 0, 2, 3, 1, 3, 2, 0, 2, 1, 2, 0, 0, 1, 1, 3, 3, 3, 2, 3, 3],
    [3, 2, 2, 2, 1, 0, 2, 3, 0, 2, 3, 1, 1, 0, 0, 0, 0, 1, 0, 2, 2, 1],
    [2, 2, 3, 1, 3, 1, 1, 3, 2, 3, 0, 2, 0, 3, 0, 3, 3, 1, 0, 0, 0, 1],
    [2, 3, 1, 2, 2, 1, 0, 2, 2, 3, 0, 0, 3, 3, 3, 1, 1, 1, 3, 0, 0, 2],
    [3, 2, 0, 2, 0, 2, 3, 1, 1, 1, 3, 2, 2, 3, 0, 0, 1, 1, 2, 3, 2, 1],
    [3, 2, 3, 3, 0, 2, 0, 2, 3, 1, 0, 1, 2, 2, 2, 0, 0, 2, 1, 3, 0, 0],
]

VALID_DIRECTIONS = {45, 90, 135, 180, 225, 270, 315, 360}


@pytest.mark.parametrize("dem", [DEM_8X22, DEM_6X22], ids=["8x22", "6x22"])
def test_unresolved_areas_get_valid_directions(session_tools, dem):
    """Check that all cells get a flow direction when areas are resolved.

    When the cells of the unresolved areas were written to the direction map,
    the list of those cells was read past its end, so rows after the last
    unresolved cell could get garbage values or the tool could crash.
    """
    dem = np.array(dem, dtype=float)
    rows, cols = dem.shape
    session_tools.g_region(s=0, n=rows, w=0, e=cols, res=1)

    _, direction = session_tools.r_fill_dir(
        input=dem, output=np.ndarray, direction=np.ndarray
    )

    assert direction.shape == dem.shape
    assert set(np.unique(direction)) <= VALID_DIRECTIONS
