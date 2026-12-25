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


@pytest.mark.parametrize("nprocs", [2, 4])
def test_threads_give_same_result(xy_dataset_session, nprocs):
    """The result must not depend on the number of threads"""
    tools = Tools(session=xy_dataset_session, consistent_return_value=True)
    values = np.random.default_rng(0).integers(0, 256, size=(30, 30)).astype(np.int32)
    tools.r_texture(input=values, output="serial", method="contrast", nprocs=1)
    tools.r_texture(input=values, output="parallel", method="contrast", nprocs=nprocs)
    tools.r_mapcalc(expression="diff = serial_Contr - parallel_Contr")
    stats = tools.r_univar(map="diff", format="json")
    # A cell which is NULL in only one of the two results would be skipped by
    # the statistics, so also check that all cells inside the margin are there.
    assert stats["n"] == 28 * 28
    assert stats["min"] == 0
    assert stats["max"] == 0
