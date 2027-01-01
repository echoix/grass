# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test drawing a sample circle in the r.li setup"""

from __future__ import annotations

import os
from io import StringIO
from types import SimpleNamespace
from typing import TYPE_CHECKING
from unittest import mock

import pytest

import grass.script as gs
from grass.tools import Tools

pytest.importorskip("wx")

if TYPE_CHECKING:
    from pathlib import Path

    from grass.script.setup import SessionHandle

pytestmark = pytest.mark.needs_solo_run


def test_circle_radius_is_in_meters(
    gui_session: SessionHandle, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The circle is drawn in pixels and created with a radius in meters"""
    from rlisetup import sampling_frame

    monkeypatch.setattr(sampling_frame.wx, "Brush", mock.Mock())
    monkeypatch.setattr(sampling_frame.wx, "Pen", mock.Mock())
    panel = mock.Mock()
    panel.mapWindow.mouse = {"begin": (0, 0), "end": (30, 40)}
    # One pixel is 10 map units, which are feet.
    panel.mapWindow.Pixel2Cell = lambda point: (10 * point[0], 10 * point[1])
    project = tmp_path / "feet"
    gs.create_project(project, epsg="2264")

    with gs.setup.init(project, env=os.environ.copy()) as session:
        monkeypatch.setenv("GISRC", session.env["GISRC"])
        sampling_frame.RLiSetupMapPanel._radiusDrawn(panel, 0, 0)

    panel.mapWindow.pdcTmp.DrawCircle.assert_called_once_with(0, 0, 50)
    radius = panel.createCircle.call_args.args[0].radius
    assert radius == pytest.approx(500 * 0.3048, rel=1e-4)


def test_click_without_dragging_makes_no_circle(gui_session: SessionHandle) -> None:
    """A radius of zero asks to draw again"""
    from rlisetup import sampling_frame

    panel = mock.Mock()
    panel.mapWindow.mouse = {"begin": (3, 4), "end": (3, 4)}

    sampling_frame.RLiSetupMapPanel._radiusDrawn(panel, 0, 0)

    panel.nextCircle.assert_called_once_with(next=False)
    panel.createCircle.assert_not_called()


def test_drawn_circle_map_has_the_extent_of_the_circle(
    gui_session: SessionHandle,
) -> None:
    """The mask and the moving window size match, whatever the raster resolution"""
    from rlisetup import sampling_frame, wizard
    from rlisetup.functions import SamplingType

    tools = Tools(session=gui_session, overwrite=True)
    tools.g_region(n=100, s=0, e=100, w=0, res=10)
    panel = mock.Mock()
    panel.mapWindow.Pixel2Cell = lambda point: point

    try:
        area = sampling_frame.RLiSetupMapPanel.writeCircle(
            panel, sampling_frame.Circle((55, 55), 20), "circle"
        )
    finally:
        gs.del_temp_region()

    info = tools.r_info(map="circle", format="json")
    assert info["east"] - info["west"] == area.region["e"] - area.region["w"] < 100

    config = StringIO()
    setup = SimpleNamespace(
        getSamplingType=lambda: SamplingType.MMVWINC,
        rasterinfo={"rows": 100, "cols": 100, "nsres": 1, "ewres": 1},
        msAreaList=[area],
    )
    wizard.RLIWizard._write_area(setup, config)

    cells = int(area.region["e"] - area.region["w"])
    assert config.getvalue().startswith(f"MASKEDSAMPLEAREA -1|-1|{cells / 100!r}|")
