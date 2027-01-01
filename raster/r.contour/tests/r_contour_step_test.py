# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for the step option of r.contour"""

import shutil
import subprocess

import pytest


@pytest.mark.parametrize(
    "options",
    [["step=-1"], ["step=nan"], ["step=0"], ["step=0", "minlevel=1", "maxlevel=3"]],
)
def test_step_must_be_positive(session_tools, session_in_mapset, options):
    """A step which is not a positive number is an error"""
    session_tools.r_mapcalc(expression="a = row() + 0.5")
    # On Windows, subprocess does not search the PATH of env for the tool.
    r_contour = shutil.which("r.contour", path=session_in_mapset.env["PATH"])
    assert r_contour
    # Run with a time limit because a negative step used to loop forever.
    result = subprocess.run(
        [r_contour, "input=a", "output=contours", *options],
        env=session_in_mapset.env,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert result.returncode != 0
    assert "step value is not allowed" in result.stderr
