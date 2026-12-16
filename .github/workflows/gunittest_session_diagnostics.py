# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later
"""Print what the gunittest pytest plugin needs to start a GRASS session

Usage: python gunittest_session_diagnostics.py PROJECT

Only the variables are printed if the project is not there yet.

Temporary step to find out why the session of the plugin does not work in a
job. Does what the plugin does: creates a temporary mapset in the project,
initializes a session, and runs a module in it.
"""

import os
import shutil
import sys
from pathlib import Path

import grass.script as gs
from grass.experimental.create import create_temporary_mapset

for name in ("GISRC", "GISBASE", "GRASS_ETCDIR", "GRASS_TEST_PROJECT"):
    print(f"{name}={os.environ.get(name)}")
project = Path(sys.argv[1])
print(f"{project} is a directory: {project.is_dir()}")
if not project.is_dir():
    sys.exit(0)
mapset = create_temporary_mapset(project.parent, location=project.name)
print(f"mapset: {mapset.path}")
session = gs.setup.init(mapset.path)
print(f"GISRC={os.environ.get('GISRC')}")
print(Path(os.environ["GISRC"]).read_text())
print(gs.read_command("g.region", flags="p"))
session.finish()
shutil.rmtree(mapset.path)
