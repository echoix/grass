# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of r.fill.dir"""

import numpy as np


def test_pit_after_null_cell_in_same_row_is_filled(session_tools):
    """A NULL cell must not stop the filling of later pits in its row"""
    # The region of the fixture is 5 rows by 6 columns.
    elevation = np.full((5, 6), 5.0)
    elevation[2, 1] = np.nan
    elevation[2, 4] = 0
    filled, _direction, _areas = session_tools.r_fill_dir(
        flags="f", input=elevation, output=np.array, direction=np.array, areas=np.array
    )
    assert filled[2, 4] == 5
