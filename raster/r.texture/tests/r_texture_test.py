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


def test_difference_variance_with_wide_value_range(xy_dataset_session):
    """Difference variance must not overflow with a wide range of values

    The square of the difference between the largest and the smallest value
    in the window is squared again, which does not fit into a 32-bit integer
    when the difference is above 215.
    """
    tools = Tools(session=xy_dataset_session, consistent_return_value=True)
    # Neighboring cells differ by 0 or 255, so every 3 by 3 window spans 255.
    values = np.indices((30, 30)).sum(axis=0) % 2 * 255
    tools.r_texture(input=values.astype(np.int32), output="tex", method="dv")
    stats = tools.r_univar(map="tex_DV", format="json")
    # At each angle, one of the two differences (0 or 255) has all the
    # probability, which gives (255**2 * 1 - 1**2) / (255**2)**2.
    expected = (255**2 - 1) / (255**2) ** 2
    assert stats["min"] == pytest.approx(expected, rel=1e-3)
    assert stats["max"] == pytest.approx(expected, rel=1e-3)


def test_difference_variance_with_three_values(xy_dataset_session):
    """Difference variance with a wide range and mixed differences

    With (sum p**2) below 1, the result depends on the window and the angle.
    """
    tools = Tools(session=xy_dataset_session, consistent_return_value=True)
    # Columns repeat 0, 100, 255, so every 3 by 3 window spans 255.
    values = np.tile([0, 100, 255], (30, 10))
    tools.r_texture(input=values.astype(np.int32), output="tex", method="dv")
    stats = tools.r_univar(map="tex_DV", format="json")
    # The result is (255**2 * sum p**2 - 1) / 255**4 averaged over the angles,
    # with p the distribution of the differences of the value indices 0, 1, 2.
    # In 10 of the 28 inner columns, the window holds the values in ascending
    # order, so all pairs differ by 1 at 0, 45, and 135 degrees and by 0 at
    # 90 degrees: sum p**2 is 1. In the other 18 columns, the order is
    # rotated, so the pairs differ by 1 or 2 with equal probability except at
    # 90 degrees: sum p**2 is (3 * 1 / 2 + 1) / 4, which is 5 / 8.
    ordered = (255**2 - 1) / 255**4
    rotated = (255**2 * 5 / 8 - 1) / 255**4
    assert stats["n"] == 28 * 28
    assert stats["min"] == pytest.approx(rotated, rel=1e-5)
    assert stats["max"] == pytest.approx(ordered, rel=1e-5)
    assert stats["mean"] == pytest.approx((10 * ordered + 18 * rotated) / 28, rel=1e-5)
