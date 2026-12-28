# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of core.conversions, which needs neither wxPython nor a wx.App"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from types import ModuleType

    from grass.script.setup import SessionHandle


@pytest.fixture(scope="module")
def conversions(gui_session: SessionHandle) -> ModuleType:
    """The core.conversions module of the installed GUI"""
    from core import conversions

    return conversions


@pytest.mark.parametrize(
    ("categories", "expected"),
    [
        ([], ""),
        ([5], "5"),
        ([1, 2], "1,2"),
        ([1, 2, 3], "1-3"),
        ([1, 2, 3, 7, 9, 10, 11, 12], "1-3,7,9-12"),
        # Categories of selected features come as strings and in any order.
        (["8", "1", "2", "3"], "8,1-3"),
    ],
)
def test_list_of_categories_to_range(
    conversions: ModuleType, categories: list[int | str], expected: str
) -> None:
    """Every given category, and no other, is in the range string"""
    assert conversions.ListOfCatsToRange(categories) == expected


def test_list_of_categories_with_non_number(conversions: ModuleType) -> None:
    """An empty string is returned for a category which is not a number"""
    assert conversions.ListOfCatsToRange(["1", "a"]) == ""


@pytest.mark.parametrize(
    ("longitude", "latitude", "expected"),
    [
        (14.5, 50.25, "14:30:00.000E; 50:15:00.000N"),
        (-122.0125, -33.5, "122:00:45.000W; 33:30:00.000S"),
        # Longitude is wrapped to the -180 to 180 range.
        (190, 10, "170:00:00.000W; 10:00:00.000N"),
        (-190, 10, "170:00:00.000E; 10:00:00.000N"),
    ],
)
def test_degrees_to_dms(
    conversions: ModuleType, longitude: float, latitude: float, expected: str
) -> None:
    """Coordinates are formatted as degrees, minutes and seconds"""
    assert conversions.Deg2DMS(longitude, latitude) == expected


@pytest.mark.parametrize(
    ("longitude", "latitude", "expected"),
    [
        ("14:30:00E", "50:15:36N", (14.5, 50.26)),
        ("122:00:45W", "33:30S", (-122.0125, -33.5)),
        ("14E", "50S", (14, -50)),
    ],
)
def test_dms_to_degrees(
    conversions: ModuleType,
    longitude: str,
    latitude: str,
    expected: tuple[float, float],
) -> None:
    """Degrees with optional minutes and seconds are converted"""
    assert conversions.DMS2Deg(longitude, latitude) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("longitude", "latitude"),
    [("14:30:00", "50:15:00N"), ("14:30:00E", "north")],
)
def test_invalid_dms_is_rejected(
    conversions: ModuleType, longitude: str, latitude: str
) -> None:
    """The status bar relies on ValueError to report a wrong coordinate"""
    with pytest.raises(ValueError):  # noqa: PT011, the error has no message
        conversions.DMS2Deg(longitude, latitude)
