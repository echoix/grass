# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test that r.li accepts the sample areas written by the setup wizard"""

from __future__ import annotations

import sys
from io import StringIO
from types import SimpleNamespace
from typing import TYPE_CHECKING
from unittest.mock import Mock

import pytest

import grass.script as gs
from grass.tools import Tools

pytest.importorskip("wx")

if TYPE_CHECKING:
    from pathlib import Path

    from grass.script.setup import SessionHandle

pytestmark = pytest.mark.needs_solo_run


@pytest.mark.parametrize("samplingtype", ["MUNITSR", "REGIONS"])
def test_drawn_areas_are_read_by_r_li(
    gui_session: SessionHandle, tmp_path: Path, samplingtype: str
) -> None:
    """The configuration of drawn areas can be used by an r.li tool"""
    tools = Tools(session=gui_session, overwrite=True)
    tools.g_region(n=10, s=0, e=10, w=0, res=1)
    tools.r_mapcalc(expression="data = 1")
    tools.r_mapcalc(expression="mask_area = 1")
    from rlisetup.functions import SamplingType
    from rlisetup.wizard import RLIWizard

    region = {"n": 8, "s": 2, "w": 2, "e": 8, "nsres": 1, "ewres": 1}
    kind = getattr(SamplingType, samplingtype)
    area = (
        region
        if kind == SamplingType.MUNITSR
        else SimpleNamespace(region=region, raster="mask_area")
    )
    wizard = SimpleNamespace(
        getSamplingType=lambda: kind,
        samplingareapage=SimpleNamespace(samplingtype=kind),
        startpage=SimpleNamespace(rast="data"),
        rasterinfo={"rows": 10, "cols": 10, "nsres": 1, "ewres": 1},
        msAreaList=[area],
        SF_X=0,
        SF_Y=0,
        SF_N=10,
        SF_W=0,
        SF_NSRES=1,
        SF_EWRES=1,
    )
    config = StringIO()
    config.write("SAMPLINGFRAME 0|0|1|1\n")

    try:
        RLIWizard._write_area(wizard, config)
    finally:
        # _write_area() leaves a temporary region set for drawn units.
        gs.del_temp_region()

    # r.li looks for the configuration in the GRASS configuration directory.
    # The names which G_config_path() uses inside GRASS_CONFIG_DIR.
    name = {"win32": "GRASS8", "darwin": "Library/GRASS8"}.get(sys.platform, ".grass8")
    config_dir = tmp_path / name / "r.li"
    config_dir.mkdir(parents=True)
    (config_dir / "areas").write_text(config.getvalue(), newline="\n")
    env = {**gui_session.env, "GRASS_CONFIG_DIR": str(tmp_path)}
    Tools(env=env).r_li_patchnum(input="data", config="areas", output="patches")


def test_moving_circle_is_written_with_its_mask(gui_session: SessionHandle) -> None:
    """r.li reads the mask of a sample area only with MASKEDSAMPLEAREA"""
    from rlisetup.functions import SamplingType
    from rlisetup.wizard import RLIWizard

    wizard = SimpleNamespace(
        getSamplingType=lambda: SamplingType.MMVWINC,
        rasterinfo={"rows": 10, "cols": 10, "nsres": 1, "ewres": 1},
        msAreaList=[
            SimpleNamespace(region={"n": 8, "s": 1, "e": 8, "w": 1}, raster="circle")
        ],
    )
    config = StringIO()

    RLIWizard._write_area(wizard, config)

    assert config.getvalue() == (
        "MASKEDSAMPLEAREA -1|-1|0.7|0.7|circle\nMOVINGWINDOW\n"
    )


def test_each_drawn_circle_has_its_own_mask(gui_session: SessionHandle) -> None:
    """Circles are in cells of the raster map and do not change the region"""
    from rlisetup.functions import SamplingType
    from rlisetup.sampling_frame import Circle, RLiSetupMapPanel
    from rlisetup.wizard import RLIWizard

    tools = Tools(session=gui_session, overwrite=True)
    tools.g_region(n=60, s=0, e=60, w=0, res=3)
    tools.r_mapcalc(expression="coarse = 1")
    tools.g_region(res=1)
    panel = Mock()
    panel.mapWindow.Pixel2Cell = lambda point: point
    circles = {"first": Circle((15, 45), 9), "second": Circle((42, 18), 12)}
    areas = [
        RLiSetupMapPanel.writeCircle(panel, circle, name)
        for name, circle in circles.items()
    ]
    wizard = SimpleNamespace(
        getSamplingType=lambda: SamplingType.MUNITSC,
        samplingareapage=SimpleNamespace(samplingtype=SamplingType.MUNITSC),
        startpage=SimpleNamespace(rast="coarse"),
        rasterinfo={"rows": 20, "cols": 20, "nsres": 3, "ewres": 3},
        msAreaList=areas,
    )
    config = StringIO()
    try:
        RLIWizard._write_area(wizard, config)
    finally:
        gs.del_temp_region()

    assert config.getvalue() == (
        "MASKEDSAMPLEAREA 0.1|0.1|0.3|0.3|first\n"
        "MASKEDSAMPLEAREA 0.5|0.5|0.4|0.4|second\n"
    )
    assert tools.r_univar(map="second", format="json")["n"] > 0


def test_small_drawn_area_has_a_cell() -> None:
    """An area smaller than half a cell is not written without cells"""
    from rlisetup.wizard import relative_size

    region = {"n": 0.4, "s": 0, "e": 0.4, "w": 0}
    rasterinfo = {"rows": 10, "cols": 20, "nsres": 1, "ewres": 1}

    assert relative_size(region, rasterinfo) == (0.1, 0.05)


def test_small_area_at_the_edge_is_inside(gui_session: SessionHandle) -> None:
    """A small area in the last half of a cell is not placed after the last row"""
    from rlisetup.functions import SamplingType
    from rlisetup.wizard import RLIWizard

    tools = Tools(session=gui_session, overwrite=True)
    tools.g_region(n=10, s=0, e=10, w=0, res=1)
    tools.r_mapcalc(expression="data = 1")
    wizard = SimpleNamespace(
        getSamplingType=lambda: SamplingType.MUNITSR,
        samplingareapage=SimpleNamespace(samplingtype=SamplingType.MUNITSR),
        startpage=SimpleNamespace(rast="data"),
        rasterinfo={"rows": 10, "cols": 10, "nsres": 1, "ewres": 1},
        msAreaList=[{"n": 0.4, "s": 0, "e": 10, "w": 9.6}],
    )
    config = StringIO()
    try:
        RLIWizard._write_area(wizard, config)
    finally:
        gs.del_temp_region()

    assert config.getvalue() == "SAMPLEAREA 0.9|0.9|0.1|0.1\n"


@pytest.mark.parametrize(
    ("start", "end", "res", "expected"),
    [(6, 24, 3, (2, 6)), (7, 26, 3, (2, 7)), (10.4, 20.6, 1, (10, 11))],
    ids=["aligned", "coarser_map", "between_cells"],
)
def test_cell_span(
    start: float, end: float, res: float, expected: tuple[int, int]
) -> None:
    """Cells are those with their center inside, also with a coarser map"""
    from rlisetup.wizard import cell_span

    assert cell_span(start, end, res) == expected
