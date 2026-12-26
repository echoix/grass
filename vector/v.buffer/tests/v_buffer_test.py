# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for v.buffer"""

from io import StringIO

from grass.tools import Tools


def test_non_finite_point_is_skipped(xy_dataset_session):
    """A point with NaN coordinates is skipped, other points are buffered"""
    tools = Tools(session=xy_dataset_session)
    tools.v_in_ascii(input=StringIO("nan|nan\n0|0\n"), output="points")
    tools.v_buffer(input="points", output="buffers", distance=1)
    assert tools.v_info(map="buffers", format="json")["areas"] == 1
