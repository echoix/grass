# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for the degree, minute, second conversion in core.utils"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from types import ModuleType

    from grass.script.setup import SessionHandle

pytest.importorskip("wx")

pytestmark = pytest.mark.needs_solo_run


@pytest.fixture(scope="module")
def utils(gui_session: SessionHandle) -> ModuleType:
    """The core.utils module, which needs a GUI session to be imported"""
    from core import utils

    return utils


@pytest.mark.parametrize(
    ("value", "precision", "expected"),
    [
        (10.5, 3, "10:30:00.000"),
        (9.9999999999, 3, "10:00:00.000"),
        (9.9999999999, 2, "10:00:00.00"),
        (10.016666666, 3, "10:01:00.000"),
        (10.00277775, 3, "10:00:10.000"),
        (10.00277775, 0, "10:00:10"),
    ],
)
def test_seconds_are_rounded_before_splitting(
    utils: ModuleType, value: float, precision: int, expected: str
) -> None:
    """Rounding never produces 60 seconds or three digits of seconds"""
    result = utils.Deg2DMS(value, value, precision=precision)

    assert result == f"{expected}E; {expected}N"


@pytest.mark.parametrize("longitude", ["", "14:30:", "14:", "14::"])
def test_empty_part_raises_value_error(utils: ModuleType, longitude: str) -> None:
    """An incomplete coordinate is reported the same way as other wrong ones"""
    with pytest.raises(ValueError):  # noqa: PT011, the error has no message
        utils.DMS2Deg(longitude, "50N")
