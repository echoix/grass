# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of v.out.ogr in a project with datum shift parameters"""

import os
import re
from io import StringIO

import pytest

import grass.script as gs
from grass.tools import Tools

PROJ4 = (
    "+proj=utm +zone=33 +ellps=bessel"
    " +towgs84=577,90,464,5.1,1.5,5.3,2.4 +units=m +no_defs"
)


def test_export_applies_datum_shift(tmp_path):
    """The export used to stop with "Unable to create OGR spatial reference"."""
    project = tmp_path / "project"
    gs.create_project(project, proj4=PROJ4)
    output = tmp_path / "points.kml"
    with gs.setup.init(project, env=os.environ.copy()) as session:
        tools = Tools(session=session)
        tools.v_in_ascii(input=StringIO("500000|5500000"), output="points")
        tools.v_out_ogr(input="points", output=output, format="KML", type="point")

    coordinates = re.search("<coordinates>(.*)</coordinates>", output.read_text())
    # From cs2cs; without the datum shift, the point is about 110 m away.
    assert [float(x) for x in coordinates[1].split(",")[:2]] == pytest.approx(
        [14.998881, 49.656882], abs=1e-5
    )
