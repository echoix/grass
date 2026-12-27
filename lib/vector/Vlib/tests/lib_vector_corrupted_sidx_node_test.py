# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later
"""Tests of reading corrupted nodes from a spatial index file

A vector map in the native format is read after its spatial index file (sidx)
was damaged past the header. The reader must stop with an error instead of
using the data it got, both when searching the file and when loading it for
an update.
"""

import io
import os
import sys
from pathlib import Path

import pytest

import grass.script as gs
from grass.exceptions import CalledModuleError
from grass.tools import Tools

# Position of the root offset of the line tree in the header, see
# dig_Wr_spidx_head().
SIDX_LINE_ROOT_OFFSET = 61
# Position of the number of branches of an internal node in the header.
SIDX_NODECARD_OFFSET = 18
# A node is its count and level followed by the branches, each made of six
# doubles and, in a small file, a 4-byte child position.
FIRST_CHILD_IN_NODE = 4 + 4 + 6 * 8
BRANCH_SIZE = 6 * 8 + 4


def to_bytes(value: int) -> bytes:
    # A file written by GRASS uses the byte order of the machine.
    return value.to_bytes(4, sys.byteorder, signed=True)


@pytest.fixture
def session(tmp_path: Path):
    """Session in a project with enough points to need a two-level tree"""
    project = tmp_path / "test"
    gs.create_project(project)
    with gs.setup.init(project, env=os.environ.copy()) as session:
        points = "".join(f"{i}|{i}\n" for i in range(30))
        Tools(session=session).v_in_ascii(input=io.StringIO(points), output="points")
        yield session


def sidx_path(session) -> Path:
    env = Tools(session=session).g_gisenv
    return Path(
        env(get="GISDBASE").text,
        env(get="LOCATION_NAME").text,
        env(get="MAPSET").text,
        "vector",
        "points",
        "sidx",
    )


def damage_sidx(session, damage: str) -> None:
    """Damage the line tree in the spatial index file of the map"""
    sidx = sidx_path(session)
    data = bytearray(sidx.read_bytes())
    field = slice(SIDX_LINE_ROOT_OFFSET, SIDX_LINE_ROOT_OFFSET + 4)
    root = int.from_bytes(data[field], sys.byteorder)
    child = root + FIRST_CHILD_IN_NODE
    if damage == "negative root position":
        data[field] = to_bytes(-1)
    elif damage == "root position past the end":
        data[field] = to_bytes(len(data))
    elif damage == "wrong root level":
        data[root + 4 : root + 8] = to_bytes(5)
    elif damage == "child pointing at its parent":
        data[child : child + 4] = to_bytes(root)
    elif damage == "negative child position":
        data[child : child + 4] = to_bytes(-1)
    elif damage == "zero child position":
        data[child : child + 4] = to_bytes(0)
    elif damage == "wrong node count":
        data[root : root + 4] = to_bytes(1)
    elif damage == "truncated root":
        del data[root + 20 :]
    sidx.write_bytes(data)


DAMAGES = [
    "negative root position",
    "root position past the end",
    "wrong root level",
    "child pointing at its parent",
    "negative child position",
    "zero child position",
    "wrong node count",
    "truncated root",
]


@pytest.mark.parametrize("damage", DAMAGES)
def test_searching_a_corrupted_sidx_fails(session, damage: str) -> None:
    damage_sidx(session, damage)
    with pytest.raises(CalledModuleError, match="Corrupted spatial index"):
        Tools(session=session).v_what(map="points", coordinates=(0, 0), distance=100)


@pytest.mark.parametrize("low_memory", [False, True])
@pytest.mark.parametrize("damage", DAMAGES)
def test_updating_a_corrupted_sidx_fails(
    session, damage: str, low_memory: bool
) -> None:
    """The index is loaded to memory, or to a file in low memory mode"""
    damage_sidx(session, damage)
    if low_memory:
        session.env["GRASS_VECTOR_LOWMEM"] = "1"
    with pytest.raises(CalledModuleError, match="Corrupted spatial index"):
        Tools(session=session).v_edit(
            map="points", tool="add", input=io.StringIO("P 1 1\n 5 5\n 1 99\n")
        )


@pytest.mark.parametrize("low_memory", [False, True])
def test_updated_sidx_is_read_again(session, low_memory: bool) -> None:
    """Valid trees pass the checks after being split, shrunk and rewritten"""
    if low_memory:
        session.env["GRASS_VECTOR_LOWMEM"] = "1"
    tools = Tools(session=session)
    added = "".join(f"P 1 1\n {i} {i % 7}\n 1 {i}\n" for i in range(100, 400))
    tools.v_edit(map="points", tool="add", input=io.StringIO(added), flags="n")
    tools.v_edit(map="points", tool="delete", cats="0-280")
    tools.v_edit(map="points", tool="add", input=io.StringIO(added), flags="n")
    found = tools.v_what(
        map="points", coordinates=(350, 0), distance=1000, format="json", flags="m"
    )
    # The deletion leaves 119 of the first added points, then 300 are added.
    assert len(found.json[0]["features"]) == 419


@pytest.mark.parametrize("low_memory", [False, True])
def test_sidx_with_negative_unused_slots_is_read(session, low_memory: bool) -> None:
    """GRASS 7.0.0beta1 to beta3 wrote -1 for unused children in low memory mode"""
    sidx = sidx_path(session)
    data = bytearray(sidx.read_bytes())
    nodecard = int.from_bytes(
        data[SIDX_NODECARD_OFFSET : SIDX_NODECARD_OFFSET + 4], sys.byteorder
    )
    root = int.from_bytes(
        data[SIDX_LINE_ROOT_OFFSET : SIDX_LINE_ROOT_OFFSET + 4], sys.byteorder
    )
    changed = 0
    for i in range(nodecard):
        child = root + FIRST_CHILD_IN_NODE + i * BRANCH_SIZE
        if data[child : child + 4] == to_bytes(0):
            data[child : child + 4] = to_bytes(-1)
            changed += 1
    assert changed
    sidx.write_bytes(data)

    if low_memory:
        session.env["GRASS_VECTOR_LOWMEM"] = "1"
    tools = Tools(session=session)

    def count_points() -> int:
        found = tools.v_what(
            map="points",
            coordinates=(0, 0),
            distance=1000,
            format="json",
            flags="m",
        )
        return len(found.json[0]["features"])

    assert count_points() == 30
    tools.v_edit(
        map="points", tool="add", input=io.StringIO("P 1 1\n 5 5\n 1 99\n"), flags="n"
    )
    assert count_points() == 31
