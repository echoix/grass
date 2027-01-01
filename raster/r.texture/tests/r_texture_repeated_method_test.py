# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test of r.texture with a method given more than once"""

from grass.tools import Tools


def test_repeated_method(session_tools: Tools) -> None:
    """The second index was not set and named a second output at random"""
    session_tools.r_mapcalc(expression="values = row() * col()")

    session_tools.r_texture(input="values", output="texture", method="asm,asm")

    result = session_tools.g_list(type="raster", pattern="texture_*", mapset=".")
    assert result.text.splitlines() == ["texture_ASM"]
