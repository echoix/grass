# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test r.fill.dir"""

import numpy as np

import grass.script.array as ga


def test_fill_pit_resolves_flat_area(session_tools, session_in_mapset):
    """A pit surrounded by a higher rim is filled and gets flow directions

    The filled pit is a flat area, so flow directions are resolved by passes
    down and up through the temporary file with the directions. The upward pass
    used to seek before the start of that file, so the tool failed with
    "File read/write operation failed" (fixed in 6eb02f665, #6666).
    """
    session_tools.r_mapcalc(
        expression=(
            "elevation = if(row() == 1 || row() == 5 || col() == 1 || col() == 6, 9, 5)"
        )
    )

    session_tools.r_fill_dir(input="elevation", output="filled", direction="direction")

    filled = ga.array("filled", null=np.nan, env=session_in_mapset.env)
    np.testing.assert_array_equal(filled, np.full((5, 6), 9))
    direction = ga.array("direction", null=np.nan, env=session_in_mapset.env)
    assert not np.isnan(direction).any()
