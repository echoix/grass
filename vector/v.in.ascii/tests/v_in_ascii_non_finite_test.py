# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

from io import StringIO

import grass.script as gs
from grass.tools import Tools


def test_non_finite_coordinates_are_skipped(xy_session):
    """A NaN point among many stopped the topology build with an assertion."""
    rows = ["nan|0|0", "inf|1|0", "0|0|nan"] + [f"{i}|{i % 3}|0" for i in range(12)]
    tools = Tools(session=xy_session, consistent_return_value=True)

    result = tools.v_in_ascii(
        input=StringIO("\n".join(rows)), output="points", z=3, flags="z"
    )

    assert "Skipped 3 points" in result.stderr
    assert gs.vector_info_topo("points", env=xy_session.env)["points"] == 12
    info = gs.vector_info("points", env=xy_session.env)
    assert (info["west"], info["east"]) == (0, 11)
    categories = tools.v_category(input="points", option="print").text.split()
    assert categories[0] == "1"


def test_non_finite_rows_do_not_decide_column_types(xy_session):
    """A skipped row neither changes a column type nor makes it invalid"""
    tools = Tools(session=xy_session)
    tools.db_connect(flags="d")

    tools.v_in_ascii(
        input=StringIO("1|2|a\nnan|nan|b\n"),
        output="typed",
        columns="x integer, y integer, name varchar(10)",
    )

    assert tools.v_db_select(map="typed", columns="x,y,name", flags="c").text == (
        "1|2|a"
    )
