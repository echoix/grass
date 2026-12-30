"""Pytest for r.proj output flags, with two list tests and two print tests."""

import os

import pytest

import grass.script as gs
from grass.tools import Tools

SRC_PROJECT = "src4326"
INPUT_MID = "input_mid"


def test_list_plain(session_3857):
    """r.proj -l lists the source raster maps as plain text."""
    tools = Tools(session=session_3857)
    result = tools.r_proj(project=SRC_PROJECT, mapset="PERMANENT", flags="l")
    assert set(result.text.split()) == {"input_mid", "input_polar"}


def test_list_json(session_3857):
    """r.proj -l with format=json lists the source raster maps."""
    tools = Tools(session=session_3857)
    result = tools.r_proj(
        project=SRC_PROJECT, mapset="PERMANENT", flags="l", format="json"
    )
    assert set(result.json) == {"input_mid", "input_polar"}


# The bound values were taken from r.proj -p on the fixture input.
def test_print_plain(session_3857):
    """r.proj -p prints the input bounds in the current projection."""
    tools = Tools(session=session_3857)
    result = tools.r_proj(
        project=SRC_PROJECT, mapset="PERMANENT", input=INPUT_MID, flags="p"
    )
    info = {}
    for line in result.text.splitlines():
        key, _, value = line.partition(":")
        info[key.strip()] = value.strip()
    assert int(info["Source cols"]) == 50
    assert int(info["Source rows"]) == 50
    assert float(info["Local north"]) == pytest.approx(5012341.66384752)
    assert float(info["Local south"]) == pytest.approx(4865942.27950318)
    assert float(info["Local west"]) == pytest.approx(-11131949.07932736)
    assert float(info["Local east"]) == pytest.approx(-11020629.58853408)


def test_print_json(session_3857):
    """r.proj -p with format=json prints the input bounds and dimensions."""
    tools = Tools(session=session_3857)
    result = tools.r_proj(
        project=SRC_PROJECT,
        mapset="PERMANENT",
        input=INPUT_MID,
        flags="p",
        format="json",
    )
    bounds = result.json
    assert bounds["cols"] == 50
    assert bounds["rows"] == 50
    assert bounds["north"] == pytest.approx(5012341.663847517)
    assert bounds["south"] == pytest.approx(4865942.279503176)
    assert bounds["west"] == pytest.approx(-11131949.079327356)
    assert bounds["east"] == pytest.approx(-11020629.588534083)


@pytest.mark.parametrize("projection", ["+proj=moll", "+proj=laea +lat_0=40 +lon_0=0"])
def test_global_input_not_trimmed_at_antimeridian(tmp_path, projection):
    """Trimming does not lose data of a global map in a region beyond the globe"""
    gs.create_project(tmp_path / "src", epsg="4326")
    with gs.setup.init(tmp_path / "src", env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.g_region(n=90, s=-90, w=-180, e=180, res=1)
        tools.r_mapcalc(expression="world = 1")
    gs.create_project(tmp_path / "dst", proj4=f"{projection} +datum=WGS84")
    with gs.setup.init(tmp_path / "dst", env=os.environ.copy()) as session:
        tools = Tools(session=session)
        region = {"n": 13000000, "s": -13000000, "w": -18000000, "e": 18000000}
        counts = []
        for name, flags in (("trimmed", ""), ("full", "n")):
            tools.g_region(**region, res=100000)
            tools.r_proj(project="src", input="world", output=name, flags=flags)
            tools.g_region(raster=name)
            counts.append(tools.r_univar(map=name, format="json")["n"])
    assert counts[0] == counts[1]
