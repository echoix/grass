# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for v.buffer"""

from io import StringIO

from grass.tools import Tools


def test_non_finite_point_is_skipped(xy_dataset_session):
    """A point with NaN coordinates is skipped, other points are buffered"""
    tools = Tools(session=xy_dataset_session)
    # The point format of v.in.ascii cannot be used to import such coordinates.
    tools.v_in_ascii(
        input=StringIO("P 1\n nan nan\nP 1\n 0 0\n"),
        output="points",
        format="standard",
        flags="n",
    )
    tools.v_buffer(input="points", output="buffers", distance=1)
    assert tools.v_info(map="buffers", format="json")["areas"] == 1
