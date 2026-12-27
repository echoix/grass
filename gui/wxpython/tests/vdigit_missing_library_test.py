# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the digitizer when the vedit library cannot be loaded"""

from __future__ import annotations

from typing import TYPE_CHECKING
import sys

import pytest

pytest.importorskip("wx")

if TYPE_CHECKING:
    from grass.script.setup import SessionHandle

pytestmark = pytest.mark.needs_solo_run


@pytest.fixture
def without_vedit(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make the vedit library fail to load for modules imported anew"""
    for name in list(sys.modules):
        if name.split(".")[0] in {"vdigit", "iclass"}:
            monkeypatch.delitem(sys.modules, name)
    monkeypatch.setitem(sys.modules, "grass.lib.vedit", None)


def test_digitizer_is_reported_missing(
    gui_session: SessionHandle, without_vedit: None
) -> None:
    """The digitizer is not offered"""
    from vdigit.main import haveVDigit

    assert not haveVDigit


def test_classification_is_reported_missing(
    gui_session: SessionHandle, without_vedit: None
) -> None:
    """The classification tool imports and reports that it cannot be used"""
    pytest.importorskip("matplotlib")
    from iclass.frame import haveIClass

    assert not haveIClass
