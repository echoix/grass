# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test selecting vector features in a map display"""

from __future__ import annotations

from types import SimpleNamespace
from typing import TYPE_CHECKING
from unittest.mock import Mock

import pytest

from grass.exceptions import ScriptError

pytest.importorskip("wx")

if TYPE_CHECKING:
    from grass.script.setup import SessionHandle

pytestmark = pytest.mark.needs_solo_run


def test_failed_query_selects_nothing(
    gui_session: SessionHandle, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A click is ignored, after reporting the error, when the query fails"""
    from gui_core import vselect

    error = Mock()
    monkeypatch.setattr(vselect, "GError", error)
    monkeypatch.setattr(
        vselect.gs, "vector_what", Mock(side_effect=ScriptError("failed"))
    )
    giface = Mock()
    giface.GetMapWindow().GetMap.return_value = SimpleNamespace(
        region={"e": 10, "w": 0}, width=100
    )
    select = vselect.VectorSelectBase(parent=None, giface=giface)
    monkeypatch.setattr(select, "GetSelectedMap", lambda: "roads")
    add_info = Mock()
    monkeypatch.setattr(select, "AddVecInfo", add_info)

    select._onMapClickHandler("mouse")

    error.assert_called_once()
    # The real dialog accepts only a window or None as its parent.
    assert error.call_args.kwargs["parent"] is giface.GetMapWindow()
    assert "roads" in error.call_args.kwargs["message"]
    add_info.assert_not_called()
