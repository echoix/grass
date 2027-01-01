# SPDX-FileCopyrightText: 2027 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test parallel univariate statistics of space time raster datasets."""

import json
import multiprocessing
import os

import pytest

import grass.script as gs
import grass.temporal as tgis
from grass.temporal import univar_statistics
from grass.tools import Tools


@pytest.mark.skipif(
    "forkserver" not in multiprocessing.get_all_start_methods(),
    reason="requires the forkserver start method",
)
def test_workers_use_current_session(tmp_path, monkeypatch):
    """Workers of a running fork server use the session of the parent process."""
    monkeypatch.setattr(
        univar_statistics, "Pool", multiprocessing.get_context("forkserver").Pool
    )
    # The first session starts the fork server, the second one reuses it.
    for value in (1, 2):
        project = tmp_path / f"project_{value}"
        gs.create_project(project)
        with (
            gs.setup.init(project, env=os.environ.copy()) as session,
            monkeypatch.context() as context,
        ):
            # tgis reads the session from os.environ.
            for key, item in session.env.items():
                context.setenv(key, item)
            tools = Tools(session=session)
            tools.g_region(rows=2, cols=2)
            for name in ("first", "second"):
                tools.r_mapcalc(expression=f"{name} = {value}")
            tools.t_create(
                type="strds",
                temporaltype="relative",
                output="series",
                title="Series",
                description="Series",
            )
            tools.t_register(
                input="series", maps="first,second", start=0, increment=1, unit="days"
            )
            tgis.init()
            output = tmp_path / f"statistics_{value}.json"
            tgis.print_gridded_dataset_univar_statistics(
                "strds",
                "series",
                str(output),
                where=None,
                extended=False,
                nprocs=2,
                format="json",
            )
            statistics = json.loads(output.read_text())
            assert [item["mean"] for item in statistics] == [value, value]
