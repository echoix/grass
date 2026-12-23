# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test r.fill.dir on elevation without any unresolved areas"""

import numpy as np
import pytest

# Valid values of the direction raster, in degrees.
DIRECTIONS = {45, 90, 135, 180, 225, 270, 315, 360}


@pytest.mark.parametrize("rows", [1, 2, 3, 6])
def test_tilted_plane_is_unchanged(session_tools, rows):
    """A plane has nothing to fill and every cell drains off the map

    Without unresolved areas there are no basins, so the watershed and
    basin-filling steps, which failed on regions with very few rows, have
    nothing to work on and the elevation has to come out as it went in.
    """
    session_tools.g_region(n=rows, s=0, w=0, e=9, res=1)
    elevation = np.add.outer(np.arange(rows) * 0.5, np.arange(9) * 2.0) + 10

    filled, direction = session_tools.r_fill_dir(
        input=elevation, output=np.array, direction=np.array
    )

    np.testing.assert_array_equal(filled, elevation)
    assert set(direction.ravel().tolist()) <= DIRECTIONS
