# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test creating sample areas in the r.li setup"""

from __future__ import annotations

from types import SimpleNamespace
from typing import TYPE_CHECKING

import pytest

import grass.script as gs
from grass.tools import Tools

pytest.importorskip("wx")

if TYPE_CHECKING:
    from grass.script.setup import SessionHandle

pytestmark = pytest.mark.needs_solo_run


def test_drawn_region_is_written_to_raster(
    gui_session: SessionHandle, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A polygon drawn as a sample region becomes a raster map"""
    tools = Tools(session=gui_session)
    tools.g_region(n=10, s=0, e=10, w=0, res=1)
    from rlisetup import sampling_frame

    # There is no application which could show a busy cursor.
    monkeypatch.setattr(
        sampling_frame,
        "wx",
        SimpleNamespace(
            BeginBusyCursor=lambda: None,
            EndBusyCursor=lambda: None,
            GetApp=lambda: SimpleNamespace(Yield=lambda: None),
        ),
    )
    panel = SimpleNamespace(catId=1)

    try:
        area = sampling_frame.RLiSetupMapPanel.writeArea(
            panel, [(2, 2), (8, 2), (8, 8), (2, 8), (2, 2)], "sample"
        )
    finally:
        # writeArea() sets WIND_OVERRIDE in os.environ and does not unset it.
        gs.del_temp_region()

    assert area.raster == "sample"
    assert tools.r_univar(map="sample", format="json")["n"] == 36


@pytest.mark.parametrize(("name", "exists"), [("present", True), ("absent", False)])
def test_check_map_exists(gui_session: SessionHandle, name: str, exists: bool) -> None:
    """Sample areas are not created over existing raster maps"""
    Tools(session=gui_session).r_mapcalc(expression="present = 1", overwrite=True)
    from rlisetup.functions import checkMapExists

    assert checkMapExists(name) is exists
