# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the distance statistics of v.univar -d"""

import io
import os

import grass.script as gs
from grass.tools import Tools


def test_all_pairs_are_measured(tmp_path):
    """Three points give three distances, including those to the last point"""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.v_in_ascii(input=io.StringIO("0|0\n1|0\n3|0\n"), output="points")

        result = tools.v_univar(map="points", type="point", flags="d", format="json")

        assert result["n"] == 3
        assert result["min"] == 1
        assert result["max"] == 3
        assert result["sum"] == 6
