# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of r.volume"""

import shutil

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


def test_mask_from_another_mapset(session_with_maps, tmp_path):
    """The mask is read from its own mapset, not the current one."""
    env = session_with_maps.env.copy()
    # A copy of the session file to not switch the mapset of the other tests.
    env["GISRC"] = str(shutil.copy(env["GISRC"], tmp_path / "gisrc"))
    tools = Tools(env=env)
    tools.g_mapset(mapset="other", flags="c")
    tools.g_region(raster="data")
    # A map with the same name as the mask, which must not be used.
    tools.r_mapcalc(expression="clumps = 2")
    env["GRASS_MASK"] = "clumps@PERMANENT"
    tools = Tools(env=env)
    expected = tools.r_volume(
        input="data", clump="clumps@PERMANENT", format="json"
    ).json
    assert tools.r_volume(input="data", format="json").json == expected
