# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test masked sample areas of the r.li tools"""

from __future__ import annotations

import os
import sys
from typing import TYPE_CHECKING

import pytest

import grass.script as gs
from grass.tools import Tools

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path


@pytest.fixture(scope="module")
def config_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Directory where r.li looks for configurations and writes results"""
    # The names which G_config_path() uses inside GRASS_CONFIG_DIR.
    name = {"win32": "GRASS8", "darwin": "Library/GRASS8"}.get(sys.platform, ".grass8")
    path = tmp_path_factory.mktemp("config") / name / "r.li"
    path.mkdir(parents=True)
    return path


@pytest.fixture(scope="module")
def tools(
    tmp_path_factory: pytest.TempPathFactory, config_dir: Path
) -> Generator[Tools]:
    """Session with a map of many patches and two masks"""
    project = tmp_path_factory.mktemp("r_li") / "project"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        # config_dir is <GRASS_CONFIG_DIR>/<name>/r.li, where name can have two parts.
        base = config_dir.parents[2 if sys.platform == "darwin" else 1]
        env = {**session.env, "GRASS_CONFIG_DIR": str(base)}
        tools = Tools(env=env)
        tools.g_region(n=10, s=0, e=10, w=0, res=1)
        tools.r_mapcalc(expression="data = (row() / 3 + col() / 3) % 2")
        tools.r_mapcalc(expression="ones = 1")
        tools.r_mapcalc(expression="left = if(col() <= 5, 1, null())")
        yield tools


def patch_number(tools: Tools, config_dir: Path, name: str, areas: str) -> str:
    """Run r.li.patchnum on the sample areas and return its text output"""
    (config_dir / name).write_text(f"SAMPLINGFRAME 0|0|1|1\n{areas}\n", newline="\n")
    tools.r_li_patchnum(input="data", config=name, output=name)
    result = config_dir / "output" / name
    return result.read_text().split("|")[-1].strip()


def test_mask_limits_the_sample_area(tools: Tools, config_dir: Path) -> None:
    """A mask of the left half gives the result of the left half"""
    half = patch_number(tools, config_dir, "half", "SAMPLEAREA 0|0|1|0.5")
    full = patch_number(tools, config_dir, "full", "SAMPLEAREA 0|0|1|1")

    result = patch_number(tools, config_dir, "masked", "MASKEDSAMPLEAREA 0|0|1|1|left")

    assert half != full
    assert result == half


def test_moving_window_with_mask(tools: Tools, config_dir: Path) -> None:
    """The name of the mask is kept for all windows"""
    for name, area in (
        ("window", "SAMPLEAREA -1|-1|0.3|0.3"),
        ("masked_window", "MASKEDSAMPLEAREA -1|-1|0.3|0.3|ones"),
    ):
        (config_dir / name).write_text(
            f"SAMPLINGFRAME 0|0|1|1\n{area}\nMOVINGWINDOW\n", newline="\n"
        )
        tools.r_li_patchnum(input="data", config=name, output=name)

    difference = "difference = window - masked_window"
    tools.r_mapcalc(expression=difference)
    stats = tools.r_univar(map="difference", format="json")
    assert stats["n"] > 0
    assert stats["min"] == stats["max"] == 0


def test_moving_window_uses_the_shape_of_the_mask(
    tools: Tools, config_dir: Path
) -> None:
    """A small mask drawn at one place is applied to every window"""
    tools.r_mapcalc(expression="cells = row() * 10 + col()")
    tools.g_region(n=7, s=4, e=8, w=5)
    # A cross of 5 cells in a window of 3 by 3 cells.
    tools.r_mapcalc(
        expression="cross = if(abs(row() - 2) + abs(col() - 2) <= 1, 1, null())"
    )
    tools.g_region(raster="cells")
    (config_dir / "cross").write_text(
        "SAMPLINGFRAME 0|0|1|1\nMASKEDSAMPLEAREA -1|-1|0.3|0.3|cross\nMOVINGWINDOW\n",
        newline="\n",
    )

    tools.r_li_richness(input="cells", config="cross", output="cross_window")

    # All cells of the map differ, so each of the 8 by 8 windows has 5 values.
    stats = tools.r_univar(map="cross_window", format="json")
    assert stats["max"] == 5
    assert stats["sum"] == 5 * 8 * 8
