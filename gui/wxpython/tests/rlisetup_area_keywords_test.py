# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test that r.li accepts the sample areas written by the setup wizard"""

from __future__ import annotations

import sys
from io import StringIO
from types import SimpleNamespace
from typing import TYPE_CHECKING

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
        rasterinfo={"rows": 10, "cols": 10},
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
        rasterinfo={"rows": 10, "cols": 10},
        msAreaList=[SimpleNamespace(radius=3, raster="circle")],
        CIR_RL=7,
        CIR_CL=7,
        _value_for_circle=lambda radius: None,
    )
    config = StringIO()

    RLIWizard._write_area(wizard, config)

    assert config.getvalue() == (
        "MASKEDSAMPLEAREA -1|-1|0.7|0.7|circle\nMOVINGWINDOW\n"
    )
