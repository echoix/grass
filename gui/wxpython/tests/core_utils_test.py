# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of helper functions in core.utils which do not need a wx.App"""

import pytest

from grass.tools import Tools

pytest.importorskip("wx")

pytestmark = pytest.mark.needs_solo_run


@pytest.fixture(scope="module")
def utils(gui_session):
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
def test_layer_name_is_fully_qualified(utils, command, expected_name, expected_command):
    """Map names are returned and written back to the command with the mapset"""
    name, found = utils.GetLayerNameFromCmd(
        command, fullyQualified=True, layerType="raster"
    )

    assert found
    assert name == expected_name
    assert command == expected_command


def test_layer_name_of_missing_map(utils):
    """A map which does not exist is reported as not found"""
    command = ["d.rast", "map=missing"]

    name, found = utils.GetLayerNameFromCmd(
        command, fullyQualified=True, layerType="raster"
    )

    assert not found
    assert name == "missing"
    assert command == ["d.rast", "map=missing"]


def test_layer_name_from_requested_parameter(utils):
    """Only the requested parameter is used when one is given"""
    command = ["d.his", "hue=elevation", "intensity=slope"]

    name, found = utils.GetLayerNameFromCmd(command, param="intensity")

    assert found
    assert name == "slope"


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
        (["1", "a"], ""),
    ],
)
def test_list_of_categories_to_range(utils, categories, expected):
    """Every given category, and no other, is in the range string"""
    assert utils.ListOfCatsToRange(categories) == expected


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
def test_degrees_to_dms(utils, longitude, latitude, expected):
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
def test_dms_to_degrees(utils, longitude, latitude, expected):
    """Degrees with optional minutes and seconds are converted"""
    assert utils.DMS2Deg(longitude, latitude) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("longitude", "latitude"),
    [("14:30:00", "50:15:00N"), ("14:30:00E", "north")],
)
def test_dms_without_hemisphere_is_rejected(utils, longitude, latitude):
    """The status bar relies on ValueError to report a wrong coordinate"""
    with pytest.raises(ValueError):  # noqa: PT011, the error has no message
        utils.DMS2Deg(longitude, latitude)
