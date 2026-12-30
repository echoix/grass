# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test what running a tool with grass.tools imports."""

import subprocess
import sys

SCRIPT = """
import sys

import grass.script as gs
from grass.tools import Tools

gs.create_project(sys.argv[1])
with gs.setup.init(sys.argv[1]) as session:
    Tools(session=session).g_region(rows=2, cols=3)
assert "numpy" not in sys.modules
# The tool manuals document this name for requesting an array.
assert gs.array.array
"""


def test_numpy_not_imported_without_arrays(tmp_path) -> None:
    """NumPy is slow to import, so it is imported only when it is needed."""
    # The test process may have NumPy already imported.
    subprocess.run([sys.executable, "-c", SCRIPT, str(tmp_path / "test")], check=True)
