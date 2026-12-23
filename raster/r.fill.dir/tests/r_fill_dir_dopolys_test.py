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
