# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of helper functions in core.utils which do not need a wx.App"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from grass.tools import Tools

if TYPE_CHECKING:
    from types import ModuleType

    from grass.script.setup import SessionHandle

pytest.importorskip("wx")

pytestmark = pytest.mark.needs_solo_run


@pytest.fixture(scope="module")
def utils(gui_session: SessionHandle) -> ModuleType:
    """The core.utils module with rasters in the current mapset"""
    tools = Tools(session=gui_session)
    tools.g_region(rows=1, cols=1)
    for name in ("elevation", "slope", "aspect"):
        tools.r_mapcalc(expression=f"{name} = 1")
    from core import utils

    return utils


@pytest.mark.parametrize(
    ("command", "expected_name", "expected_command"),
    [
        (
            ["d.rast", "map=elevation"],
            "elevation@PERMANENT",
            ["d.rast", "map=elevation@PERMANENT"],
        ),
        (
            ["d.rast", "map=elevation@PERMANENT"],
            "elevation@PERMANENT",
            ["d.rast", "map=elevation@PERMANENT"],
        ),
        # The value of the first parameter given without its name.
        (
            ["d.rast", "elevation"],
            "elevation@PERMANENT",
            ["d.rast", "map=elevation@PERMANENT"],
        ),
        (
            ["d.rgb", "red=elevation", "green=slope", "blue=aspect"],
            "elevation@PERMANENT\nslope@PERMANENT\naspect@PERMANENT",
            [
                "d.rgb",
                "red=elevation@PERMANENT",
                "green=slope@PERMANENT",
                "blue=aspect@PERMANENT",
            ],
        ),
    ],
)
def test_layer_name_is_fully_qualified(
    utils: ModuleType,
    command: list[str],
    expected_name: str,
    expected_command: list[str],
) -> None:
    """Map names are returned and written back to the command with the mapset"""
    name, found = utils.GetLayerNameFromCmd(
        command, fullyQualified=True, layerType="raster"
    )

    assert found
    assert name == expected_name
    assert command == expected_command


def test_layer_name_of_missing_map(utils: ModuleType) -> None:
    """A map which does not exist is reported as not found"""
    command = ["d.rast", "map=missing"]

    name, found = utils.GetLayerNameFromCmd(
        command, fullyQualified=True, layerType="raster"
    )

    assert not found
    assert name == "missing"
    assert command == ["d.rast", "map=missing"]


def test_layer_name_from_requested_parameter(utils: ModuleType) -> None:
    """Only the requested parameter is used when one is given"""
    command = ["d.his", "hue=elevation", "intensity=slope"]

    name, found = utils.GetLayerNameFromCmd(command, param="intensity")

    assert found
    assert name == "slope"


@pytest.mark.parametrize(
    ("command", "expected_command"),
    [
        # The layer number is not a map name.
        (["d.vect", "map=roads", "layer=1"], ["d.vect", "map=roads", "layer=1"]),
        # Flags are skipped when looking for the first parameter.
        (["d.vect", "-c", "roads"], ["d.vect", "-c", "map=roads"]),
    ],
)
def test_layer_name_of_vector_command(
    utils: ModuleType, command: list[str], expected_command: list[str]
) -> None:
    """Only the map name is returned, without the mapset by default"""
    assert utils.GetLayerNameFromCmd(command) == ("roads", True)
    assert command == expected_command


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
    utils: ModuleType, categories: list[int | str], expected: str
) -> None:
    """Every given category, and no other, is in the range string"""
    assert utils.ListOfCatsToRange(categories) == expected


def test_list_of_categories_with_non_number(utils: ModuleType) -> None:
    """An empty string is returned for a category which is not a number"""
    assert utils.ListOfCatsToRange(["1", "a"]) == ""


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
    utils: ModuleType, longitude: float, latitude: float, expected: str
) -> None:
    """Coordinates are formatted as degrees, minutes and seconds"""
    assert utils.Deg2DMS(longitude, latitude) == expected


@pytest.mark.parametrize(
    ("longitude", "latitude", "expected"),
    [
        ("14:30:00E", "50:15:36N", (14.5, 50.26)),
        ("122:00:45W", "33:30S", (-122.0125, -33.5)),
        ("14E", "50S", (14, -50)),
    ],
)
def test_dms_to_degrees(
    utils: ModuleType, longitude: str, latitude: str, expected: tuple[float, float]
) -> None:
    """Degrees with optional minutes and seconds are converted"""
    assert utils.DMS2Deg(longitude, latitude) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("longitude", "latitude"),
    [("14:30:00", "50:15:00N"), ("14:30:00E", "north")],
)
def test_invalid_dms_is_rejected(
    utils: ModuleType, longitude: str, latitude: str
) -> None:
    """The status bar relies on ValueError to report a wrong coordinate"""
    with pytest.raises(ValueError):  # noqa: PT011, the error has no message
        utils.DMS2Deg(longitude, latitude)
