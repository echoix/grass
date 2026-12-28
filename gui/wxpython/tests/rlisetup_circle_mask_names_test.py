# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test writing circular sample units in the r.li setup"""

from __future__ import annotations

from io import StringIO
from types import SimpleNamespace
from typing import TYPE_CHECKING

import pytest

import grass.script as gs
from grass.tools import Tools

pytest.importorskip("wx")

if TYPE_CHECKING:
    from grass.script.setup import SessionHandle

pytestmark = pytest.mark.needs_solo_run


def test_each_circle_uses_its_own_mask(gui_session: SessionHandle) -> None:
    """The line of a drawn circle names the raster map of that circle"""
    tools = Tools(session=gui_session, overwrite=True)
    tools.g_region(n=10, s=0, e=10, w=0, res=1)
    tools.r_mapcalc(expression="data = 1")
    from rlisetup.functions import SamplingType
    from rlisetup.wizard import RLIWizard

    region = {"n": 8, "s": 2, "w": 2, "e": 8, "nsres": 1, "ewres": 1}
    wizard = SimpleNamespace(
        getSamplingType=lambda: SamplingType.MUNITSC,
        samplingareapage=SimpleNamespace(samplingtype=SamplingType.MUNITSC),
        startpage=SimpleNamespace(rast="data"),
        rasterinfo={"rows": 10, "cols": 10, "nsres": 1, "ewres": 1},
        msAreaList=[
            SimpleNamespace(region=region, raster=name)
            for name in ("circle1", "circle2")
        ],
    )
    config = StringIO()

    try:
        RLIWizard._write_area(wizard, config)
    finally:
        # _write_area() leaves a temporary region set.
        gs.del_temp_region()

    masks = [line.split("|")[-1] for line in config.getvalue().splitlines()]
    assert masks == ["circle1", "circle2"]
