# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the single-cell pit filling of r.fill.dir"""

import numpy as np


def test_cells_next_to_null_are_not_raised(session_tools):
    """A cell next to a NULL cell drains into it, so it is not a pit

    The elevation is a tilted plane, which has no pits, with one NULL cell.
    With -f only single-cell pits are filled, so nothing may change.
    """
    # The region of the fixture is 5 rows by 6 columns.
    elevation = np.add.outer(np.arange(5) * 10.0, -np.arange(6)) + 10
    elevation[2, 3] = np.nan

    filled, _direction, _areas = session_tools.r_fill_dir(
        flags="f", input=elevation, output=np.array, direction=np.array, areas=np.array
    )

    valid = ~np.isnan(elevation)
    np.testing.assert_array_equal(filled[valid], elevation[valid])
