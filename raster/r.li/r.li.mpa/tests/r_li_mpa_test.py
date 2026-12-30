# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test r.li.mpa with masked sample areas"""

from __future__ import annotations

import os
import sys
from typing import TYPE_CHECKING

import pytest

import grass.script as gs
from grass.tools import Tools

if TYPE_CHECKING:
    from pathlib import Path


@pytest.mark.parametrize("expression", ["col()", "float(col())", "double(col())"])
def test_mask_of_one_area_does_not_change_the_next(
    tmp_path: Path, expression: str
) -> None:
    """Areas which share cells have their own results"""
    project = tmp_path / "project"
    gs.create_project(project)
    # The names which G_config_path() uses inside GRASS_CONFIG_DIR.
    name = {"win32": "GRASS8", "darwin": "Library/GRASS8"}.get(sys.platform, ".grass8")
    config_dir = tmp_path / name / "r.li"
    config_dir.mkdir(parents=True)
    # The first area only takes up the first mask, which r.li.daemon can lose.
    (config_dir / "areas").write_text(
        "SAMPLINGFRAME 0|0|1|1\n"
        "MASKEDSAMPLEAREA 0|0|1|1|left\n"
        "MASKEDSAMPLEAREA 0|0|1|1|left\n"
        "MASKEDSAMPLEAREA 0|0|1|1|right\n",
        newline="\n",
    )
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(env={**session.env, "GRASS_CONFIG_DIR": str(tmp_path)})
        tools.g_region(n=10, s=0, e=10, w=0, res=1)
        tools.r_mapcalc(expression=f"data = {expression}")
        tools.r_mapcalc(expression="left = if(col() <= 5, 1, null())")
        tools.r_mapcalc(expression="right = if(col() > 5, 1, null())")

        tools.r_li_mpa(input="data", config="areas", output="mpa")

    lines = (config_dir / "output" / "mpa").read_text().splitlines()
    assert [float(line.split("|")[-1]) for line in lines[1:]] == [3, 8]
