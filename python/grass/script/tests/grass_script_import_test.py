# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test what importing grass.script imports."""

import subprocess
import sys

import pytest

SCRIPT = """
import sys

import grass.script

for name in ("csv", "random", "tempfile", "uuid", "grass.script.raster"):
    assert name not in sys.modules, name
"""


@pytest.mark.skipif(
    sys.version_info < (3, 15), reason="Python uses __lazy_modules__ since 3.15"
)
def test_lazy_modules() -> None:
    """Modules listed in __lazy_modules__ are imported only when they are used."""
    # The test process may have the modules already imported.
    subprocess.run([sys.executable, "-c", SCRIPT], check=True)
