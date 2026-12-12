# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of r.volume"""

import pytest

from grass.tools import Tools


@pytest.mark.parametrize("mask_name", [None, "custom_mask"])
def test_mask_as_clump_map(session_with_maps, mask_name):
    """The raster mask is used when no clump map is given.

    The mask can have a name other than MASK, set by the GRASS_MASK variable.
    """
    env = session_with_maps.env.copy()
    if mask_name:
        env["GRASS_MASK"] = mask_name
    tools = Tools(env=env)
    expected = tools.r_volume(input="data", clump="clumps", format="json").json
    tools.r_mask(raster="clumps")
    try:
        result = tools.r_volume(input="data", format="json").json
    finally:
        tools.r_mask(flags="r")
    assert result == expected
