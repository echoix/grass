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
