# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test drawing a sample rectangle in the r.li setup"""

from __future__ import annotations

import os
from types import SimpleNamespace
from typing import TYPE_CHECKING
from unittest import mock

import pytest

from grass.tools import Tools

wx = pytest.importorskip("wx")

if TYPE_CHECKING:
    from grass.script.setup import SessionHandle

pytestmark = pytest.mark.needs_solo_run


def test_drawn_rectangle_leaves_no_temporary_region(
    gui_session: SessionHandle, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Accepting a rectangle reports its region without keeping it set"""
    Tools(session=gui_session).g_region(n=10, s=0, e=10, w=0, res=1)
    from rlisetup import sampling_frame

    dialog = mock.Mock()
    dialog.return_value.ShowModal.return_value = wx.ID_YES
    monkeypatch.setattr(sampling_frame.wx, "MessageDialog", dialog)
    panel = mock.Mock(samplingtype=sampling_frame.SamplingType.MUNITSR)
    panel.mapWindow.Pixel2Cell = lambda point: point
    panel.mapWindow.mouse = {"begin": (2, 3), "end": (6, 8)}
    item = SimpleNamespace(SetCoords=mock.Mock(), SetPropertyVal=mock.Mock())
    panel._registeredGraphics.GetItem.return_value = item

    try:
        sampling_frame.RLiSetupMapPanel._rectangleDrawn(panel)
        leaked = os.environ.get("WIND_OVERRIDE")
    finally:
        # Do not leave a temporary region to other tests in this process.
        os.environ.pop("WIND_OVERRIDE", None)

    assert leaked is None
    region = panel.sampleFrameChanged.emit.call_args.kwargs["region"]
    assert (region["n"], region["s"], region["w"], region["e"]) == (8, 3, 2, 6)
