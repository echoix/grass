# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for r.texture"""

import pytest

from grass.tools import ToolError


def test_no_method_is_an_error(session_tools):
    """Without method or -a, r.texture stops with an error instead of crashing"""
    with pytest.raises(ToolError, match="method"):
        session_tools.r_texture(input="rows_raster", output="texture")
