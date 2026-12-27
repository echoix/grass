# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test drawing a sample circle in the r.li setup"""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest import mock

import pytest

pytest.importorskip("wx")

if TYPE_CHECKING:
    from grass.script.setup import SessionHandle

pytestmark = pytest.mark.needs_solo_run


def test_circle_radius_is_in_map_units(
    gui_session: SessionHandle, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The circle is drawn in pixels and created with a radius in map units"""
    from rlisetup import sampling_frame

    monkeypatch.setattr(sampling_frame.wx, "Brush", mock.Mock())
    monkeypatch.setattr(sampling_frame.wx, "Pen", mock.Mock())
    panel = mock.Mock()
    panel.mapWindow.mouse = {"begin": (0, 0), "end": (30, 40)}
    # One pixel is 10 map units.
    panel.mapWindow.Pixel2Cell = lambda point: (10 * point[0], 10 * point[1])
    panel.mapWindow.Distance.return_value = (50, (30, 40))

    sampling_frame.RLiSetupMapPanel._radiusDrawn(panel, 0, 0)

    panel.mapWindow.pdcTmp.DrawCircle.assert_called_once_with(0, 0, 50)
    assert panel.createCircle.call_args.args[0].radius == 500
