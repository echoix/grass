# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test how the timeline tool reports datasets which it cannot draw"""

from __future__ import annotations

from types import SimpleNamespace
from typing import TYPE_CHECKING
from unittest import mock

import pytest

wx = pytest.importorskip("wx")
pytest.importorskip("matplotlib")

if TYPE_CHECKING:
    from grass.script.setup import SessionHandle

pytestmark = pytest.mark.needs_solo_run


def dataset(unit: str) -> mock.Mock:
    """A dataset with relative time in the given unit"""
    sp = mock.Mock()
    sp.is_in_db.return_value = True
    sp.get_temporal_type.return_value = "relative"
    sp.get_relative_time.return_value = (0, 1, unit)
    sp.get_registered_maps.return_value = [("map", 0, 1, 1, 0, 0, 1)]
    return sp


def test_different_time_units_are_reported(
    gui_session: SessionHandle, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The error dialog is shown and nothing is drawn"""
    from timeline import frame

    datasets = iter([dataset("days"), dataset("months")])
    monkeypatch.setattr(frame.tgis, "dataset_factory", lambda *args: next(datasets))
    message_box = mock.Mock()
    monkeypatch.setattr(wx, "MessageBox", message_box)
    panel = SimpleNamespace(dbif=None)

    loaded = frame.TimelineFrame._getData(
        panel, [("a", "PERMANENT", "strds"), ("b", "PERMANENT", "strds")]
    )

    assert loaded is False
    assert "different time unit" in message_box.call_args.kwargs["message"]
