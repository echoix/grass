# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test drawing a sample circle in the r.li setup"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING
from unittest import mock

import pytest

import grass.script as gs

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
