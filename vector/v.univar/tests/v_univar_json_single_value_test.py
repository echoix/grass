# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the JSON output of v.univar for a single value"""

import io
import os

import grass.script as gs
from grass.tools import Tools


def test_undefined_statistics_are_null(tmp_path):
    """Keys of statistics which are undefined for one value were missing"""
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.v_in_ascii(
            input=io.StringIO("0|0|5\n"),
            output="points",
            columns="x double, y double, height double",
        )

        result = tools.v_univar(
            map="points", column="height", type="point", format="json"
        )

    assert result["n"] == 1
    assert result["population_variance"] == 0
    for key in ("sample_stddev", "sample_variance", "kurtosis", "skewness"):
        assert result[key] is None
