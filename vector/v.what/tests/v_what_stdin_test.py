# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test reading coordinates from standard input"""

from __future__ import annotations

import os
from io import StringIO
from typing import TYPE_CHECKING

import grass.script as gs
from grass.tools import Tools

if TYPE_CHECKING:
    from pathlib import Path


def test_coordinates_from_standard_input(tmp_path: Path) -> None:
    """Each line of standard input is queried"""
    project = tmp_path / "test"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.v_in_ascii(input=StringIO("1|1\n2|2\n"), output="points")

        result = tools.run_cmd(
            ["v.what", "map=points", "coordinates=-", "distance=0.1", "-g"],
            input="1,1\n2,2\n",
        )

        assert result.text.count("Type=Point") == 2
