# SPDX-License-Identifier: GPL-2.0-or-later

"""Test v.proj coordinate correctness.

With smax=0 (no densification) v.proj transforms all vertices of a line
in one GPJ_transform_array() call, while with densification enabled each
vertex goes through a separate GPJ_transform() call. Both paths must
produce the same coordinates.
"""

import io
import os

import pytest

import grass.script as gs
from grass.tools import Tools


def read_line_coords(tools, vector_map):
    """Return list of (x, y) vertex tuples of the single line in the map"""
    ascii_out = tools.v_out_ascii(input=vector_map, format="standard", type="line")
    coords = []
    for line in ascii_out.text.splitlines():
        parts = line.split()
        if len(parts) == 2 and "." in parts[0]:
            coords.append((float(parts[0]), float(parts[1])))
    return coords


def test_smax_zero_matches_per_vertex_path(reprojection_session):
    """All vertices must be reprojected, not just the first one"""
    tools = Tools(session=reprojection_session.session)
    tools.v_proj(
        project=reprojection_session.source, input="line", output="batch", smax=0
    )
    tools.v_proj(project=reprojection_session.source, input="line", output="per_vertex")
    batch = read_line_coords(tools, "batch")
    per_vertex = read_line_coords(tools, "per_vertex")
    assert len(batch) == 3
    assert batch == [pytest.approx(xy) for xy in per_vertex]


def test_height_of_point_is_converted(tmp_path):
    """With -z, the converted height of a point was not written"""
    source = tmp_path / "source"
    target = tmp_path / "target"
    gs.create_project(source, epsg=4979)
    gs.create_project(target, epsg=4979)
    with gs.setup.init(source, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.v_in_ascii(
            input=io.StringIO("-75|45|100\n"), output="point", z=3, flags="z"
        )
    with gs.setup.init(target, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.g_region(n=46, s=44, e=-74, w=-76, res=1)
        tools.v_proj(
            dbase=tmp_path,
            project="source",
            input="point",
            output="point",
            # A fixed offset does not depend on the PROJ version and its grids.
            pipeline="+proj=geogoffset +dh=-10",
            flags="z",
        )
        text = tools.v_out_ascii(input="point", format="point", precision=2).text

    height = float(text.split("|")[2])
    assert height == pytest.approx(90)
