# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the areas output of r.fill.dir"""

import numpy as np
import pytest


def test_no_area_left_after_filling(session_tools):
    """A filled pit must not stay marked in the areas map"""
    # A pit with a flat floor, which is filled up to the surrounding wall.
    elevation = np.pad(np.ones((4, 4)), 1, constant_values=5)
    session_tools.g_region(n=6, s=0, w=0, e=6, res=1)

    _filled, _direction, areas = session_tools.r_fill_dir(
        input=elevation, output=np.array, direction=np.array, areas=np.array
    )

    np.testing.assert_array_equal(areas, -1)


@pytest.mark.parametrize("flags", ["", "f"])
def test_tilted_plane_has_no_areas(session_tools, flags):
    """Elevation without any pit must give an areas map without areas"""
    elevation = np.add.outer(np.arange(6) * 0.5, np.arange(9) * 2.0) + 10
    session_tools.g_region(n=6, s=0, w=0, e=9, res=1)

    _filled, _direction, areas = session_tools.r_fill_dir(
        flags=flags,
        input=elevation,
        output=np.array,
        direction=np.array,
        areas=np.array,
    )

    np.testing.assert_array_equal(areas, -1)
