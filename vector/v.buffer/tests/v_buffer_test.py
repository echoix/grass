# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for v.buffer"""

from io import StringIO

import pytest

from grass.script.setup import SessionHandle
from grass.tools import Tools


@pytest.mark.parametrize("native", [False, True])
def test_features_without_finite_coordinates_are_skipped(
    xy_dataset_session: SessionHandle, native: bool
) -> None:
    """Features with no finite vertex are skipped, other features are buffered"""
    env = xy_dataset_session.env.copy()
    if native:
        # Use the native algorithm also when GRASS is built with GEOS.
        env["GRASS_VECTOR_BUFFER"] = "1"
    tools = Tools(session=xy_dataset_session, env=env)
    # Two points and a line without a finite vertex, then a point and a line
    # with one NaN vertex, which can be buffered.
    # The point format of v.in.ascii cannot be used to import such coordinates.
    tools.v_in_ascii(
        input=StringIO(
            "P 1\n nan nan\n"
            "P 1\n inf 0\n"
            "L 2\n nan nan\n nan nan\n"
            "P 1\n 0 0\n"
            "L 3\n 100 0\n nan nan\n 110 0\n"
        ),
        output="features",
        format="standard",
        flags="n",
    )
    tools.v_buffer(input="features", output="buffers", distance=1)
    assert tools.v_info(map="buffers", format="json")["areas"] == 2
