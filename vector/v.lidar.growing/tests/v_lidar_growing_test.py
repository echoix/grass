# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for v.lidar.growing"""

from io import StringIO

import pytest

from grass.script.setup import SessionHandle
from grass.tools import ToolError, Tools


def test_input_without_interpolation_table_is_an_error(
    xy_dataset_session: SessionHandle,
) -> None:
    """An input which is not from v.lidar.edgedetection is rejected"""
    tools = Tools(session=xy_dataset_session)
    tools.v_in_ascii(input=StringIO("1|1|1\n2|2|2\n"), output="points", z=3, flags="z")
    with pytest.raises(ToolError, match=r"v\.lidar\.edgedetection"):
        tools.v_lidar_growing(input="points", output="grown", first="points")
    assert not tools.g_list(type="vector", pattern="grown", format="json")
