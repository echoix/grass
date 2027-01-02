# SPDX-FileCopyrightText: 2027 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of v.outlier"""

from io import StringIO

from grass.tools import Tools


def test_estimation_keeps_existing_table(xy_dataset_session):
    """-e only reports point density, so it must not drop the <output>_aux table"""
    tools = Tools(session=xy_dataset_session)
    tools.v_in_ascii(input=StringIO("1|2|3\n"), output="points", z=3, flags="z")
    tools.db_connect(flags="d")
    tools.db_execute(sql="CREATE TABLE result_aux (x INTEGER)")

    tools.v_outlier(input="points", output="result", outlier="bad", flags="e")

    # Fails if the table was dropped.
    tools.db_select(sql="SELECT * FROM result_aux")
