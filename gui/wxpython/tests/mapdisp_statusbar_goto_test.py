# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test reading the coordinates of Go To in the status bar"""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import Mock

import pytest

pytest.importorskip("wx")

if TYPE_CHECKING:
    from grass.script.setup import SessionHandle

pytestmark = pytest.mark.needs_solo_run


@pytest.mark.parametrize(
    ("east", "north"), [("14.5", " -50.25"), ("14:30:00E", "50:15:00S")]
)
def test_latlong_coordinates(gui_session: SessionHandle, east: str, north: str) -> None:
    """Both formats which the status bar shows can be entered"""
    from mapdisp.statusbar import SbGoTo

    item = Mock()
    item.mapFrame.GetMap.return_value.projinfo = {"proj": "ll"}
    item._parseLatLong = lambda e, n: SbGoTo._parseLatLong(item, e, n)

    result = SbGoTo.ReprojectENToMap(item, east, north, False)

    assert result == (14.5, -50.25)
