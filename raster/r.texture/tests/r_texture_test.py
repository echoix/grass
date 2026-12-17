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


@pytest.mark.parametrize("nprocs", [2, 4])
def test_threads_give_same_result(xy_dataset_session, nprocs):
    """The result must not depend on the number of threads"""
    tools = Tools(session=xy_dataset_session, consistent_return_value=True)
    values = np.random.default_rng(0).integers(0, 256, size=(30, 30)).astype(np.int32)
    tools.r_texture(input=values, output="serial", method="contrast", nprocs=1)
    tools.r_texture(input=values, output="parallel", method="contrast", nprocs=nprocs)
    tools.r_mapcalc(expression="diff = serial_Contr - parallel_Contr")
    stats = tools.r_univar(map="diff", format="json")
    assert stats["min"] == 0
    assert stats["max"] == 0
