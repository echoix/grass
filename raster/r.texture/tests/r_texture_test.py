# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of r.texture"""

import os

import numpy as np
import pytest

import grass.script as gs
from grass.tools import Tools


@pytest.fixture
def xy_dataset_session(tmp_path):
    """Active session in an XY project with a 30 by 30 region"""
    project = tmp_path / "xy_test"
    gs.create_project(project)
    with (
        gs.setup.init(project, env=os.environ.copy()) as session,
        Tools(session=session) as tools,
    ):
        tools.g_region(s=0, n=30, w=0, e=30, res=1)
        yield session


def test_measures_with_wide_value_range(xy_dataset_session):
    """Sum and difference measures use the values, not their indices

    Every 3 by 3 window of a checkerboard of 0 and 255 spans 255. At each
    angle, all pairs have the same sum (255 at 0 and 90 degrees, 0 or 510
    in equal parts at 45 and 135 degrees) and the same difference.
    """
    tools = Tools(session=xy_dataset_session, consistent_return_value=True)
    values = np.indices((30, 30)).sum(axis=0) % 2 * 255
    tools.r_texture(input=values.astype(np.int32), output="tex", method="sa,sv,dv")
    # The sum variance is 0 at 0 and 90 degrees and 255 ** 2 at the diagonals.
    for name, expected in (("SA", 255), ("SV", 255**2 / 2), ("DV", 0)):
        stats = tools.r_univar(map=f"tex_{name}", format="json")
        assert stats["min"] == pytest.approx(expected, rel=1e-6), name
        assert stats["max"] == pytest.approx(expected, rel=1e-6), name


def test_difference_variance_with_three_values(xy_dataset_session):
    """Difference variance is the variance of the distribution of differences"""
    tools = Tools(session=xy_dataset_session, consistent_return_value=True)
    # Columns repeat 0, 100, 255, so every 3 by 3 window spans 255.
    values = np.tile([0, 100, 255], (30, 10))
    tools.r_texture(input=values.astype(np.int32), output="tex", method="dv")
    stats = tools.r_univar(map="tex_DV", format="json")
    # At 0, 45, and 135 degrees, the pairs join adjacent columns, and half of
    # them have each of two differences: 100 and 155, 155 and 255, or 255 and
    # 100, depending on the column at the center of the window. The variance is
    # then the square of half the gap. At 90 degrees, all differences are 0.
    # The result is the mean over the four angles.
    variances = [3 / 4 * (gap / 2) ** 2 for gap in (55, 100, 155)]
    assert stats["n"] == 28 * 28
    assert stats["min"] == pytest.approx(variances[0], rel=1e-6)
    assert stats["max"] == pytest.approx(variances[2], rel=1e-6)
    # Of the 28 inner columns, 10 have the first pair of differences.
    mean = np.dot([10, 9, 9], variances) / 28
    assert stats["mean"] == pytest.approx(mean, rel=1e-6)
