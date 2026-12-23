# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the labeling of unresolved areas in r.fill.dir"""

import numpy as np


def test_large_flat_area(session_tools):
    """A large flat area must not overflow the stack"""
    size = 400
    session_tools.g_region(n=size, s=0, w=0, e=size, res=1)
    # A flat floor surrounded by a wall has nowhere to drain.
    elevation = np.pad(np.ones((size - 2, size - 2)), 1, constant_values=5)

    _filled, _direction, areas = session_tools.r_fill_dir(
        flags="f", input=elevation, output=np.array, direction=np.array, areas=np.array
    )

    assert np.all(areas[1:-1, 1:-1] == 1)


def test_diagonal_cells_form_one_area(session_tools):
    """Cells touching only at a corner are one area, separated cells are not"""
    elevation = np.full((4, 7), 5.0)
    elevation[1, 1] = elevation[2, 2] = 1
    elevation[1, 5] = elevation[2, 5] = 1
    session_tools.g_region(n=4, s=0, w=0, e=7, res=1)

    _filled, _direction, areas = session_tools.r_fill_dir(
        flags="f", input=elevation, output=np.array, direction=np.array, areas=np.array
    )

    expected = np.full((4, 7), -1)
    expected[1, 1] = expected[2, 2] = 1
    expected[1, 5] = expected[2, 5] = 2
    np.testing.assert_array_equal(areas, expected)
