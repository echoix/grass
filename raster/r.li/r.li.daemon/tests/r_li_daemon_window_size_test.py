# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test moving windows of the r.li tools which are large for the map"""

import os
import sys

import pytest

import grass.script as gs
from grass.tools import Tools


@pytest.mark.parametrize(("size", "positions"), [(0.7, 16), (1, 1)])
def test_large_moving_window(tmp_path, size, positions):
    """A window larger than half of the map was not computed at all"""
    # The names which G_config_path() uses inside GRASS_CONFIG_DIR.
    name = {"win32": "GRASS8", "darwin": "Library/GRASS8"}.get(sys.platform, ".grass8")
    config_dir = tmp_path / name / "r.li"
    config_dir.mkdir(parents=True)
    (config_dir / "window").write_text(
        f"SAMPLINGFRAME 0|0|1|1\nSAMPLEAREA -1|-1|{size}|{size}\nMOVINGWINDOW\n",
        newline="\n",
    )
    project = tmp_path / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(env={**session.env, "GRASS_CONFIG_DIR": str(tmp_path)})
        tools.g_region(n=10, s=0, e=10, w=0, res=1)
        tools.r_mapcalc(expression="data = (row() + col()) % 2")

        tools.r_li_richness(input="data", config="window", output="result")
        stats = tools.r_univar(map="result", format="json")

    assert stats["n"] == positions
    assert stats["min"] == stats["max"] == 2
