# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the Region class of grass.pygrass.gis.region."""

import subprocess
import sys

SCRIPT = """
import sys

import grass.script as gs

gs.create_project(sys.argv[1])
with gs.setup.init(sys.argv[1]):
    from grass.pygrass.gis.region import Region

    assert Region().rows == 1
assert "grass.lib.raster" not in sys.modules
"""


def test_raster_library_not_imported(tmp_path) -> None:
    """The raster library is slow to load, so only the methods using it import it."""
    # The test process may have the raster library already imported.
    subprocess.run([sys.executable, "-c", SCRIPT, str(tmp_path / "test")], check=True)
