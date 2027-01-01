# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for r.texture"""

import pytest

from grass.tools import ToolError, Tools


def test_no_method_is_an_error(session_tools: Tools) -> None:
    """Without method or -a, r.texture stops with an error instead of crashing"""
    with pytest.raises(ToolError, match="At least one of the following options"):
        session_tools.r_texture(input="rows_raster", output="texture")


@pytest.mark.parametrize("method", [",", ",,"])
def test_empty_method_is_an_error(session_tools: Tools, method: str) -> None:
    """A method option without any measure in it is an error"""
    with pytest.raises(ToolError, match="Nothing to compute"):
        session_tools.r_texture(input="rows_raster", output="texture", method=method)


def test_all_measures_without_method(session_tools: Tools) -> None:
    """The -a flag works without the method option"""
    session_tools.r_texture(input="rows_raster", output="texture", flags="a")
    assert session_tools.g_list(type="raster", pattern="texture_*", format="json")
