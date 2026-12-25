# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test v.profile output"""

from io import StringIO
import json

import pytest

from grass.tools import Tools


@pytest.fixture
def profile_session(xy_dataset_session):
    """Session with a line map and a point map with columns of different types"""
    tools = Tools(session=xy_dataset_session)
    tools.v_in_ascii(
        input=StringIO("L 2\n 0 1\n 10 1\n"),
        output="line",
        format="standard",
        flags="n",
    )
    tools.v_in_ascii(
        input=StringIO("2|1|1|7|2.5|007|3\n5|1|2|8|1.4|b|4\n"),
        output="points",
        separator="pipe",
        cat=3,
        columns=(
            "x double precision, y double precision, cat integer, "
            "int_col integer, dbl_col double precision, txt_col text, small_col smallint"
        ),
    )
    tools.v_db_addcolumn(map="points", columns="date_col date")
    tools.db_execute(sql="UPDATE points SET date_col = '2026-01-02'")
    return xy_dataset_session


def test_json_attribute_types(profile_session):
    """Numbers are not quoted in JSON output, text and dates are

    Values of DOUBLE PRECISION columns used to be quoted as strings.
    """
    tools = Tools(session=profile_session)
    result = tools.v_profile(
        input="points", profile_map="line", buffer=1, format="json"
    )
    features = json.loads(result.stdout)

    assert [feature["category"] for feature in features] == [1, 2]
    for feature in features:
        attributes = feature["attributes"]
        assert type(attributes["int_col"]) is int
        assert type(attributes["dbl_col"]) is float
        assert type(attributes["small_col"]) is int
        assert isinstance(attributes["txt_col"], str)
        assert attributes["date_col"] == "2026-01-02"
    assert features[0]["attributes"]["int_col"] == 7
    assert features[0]["attributes"]["dbl_col"] == pytest.approx(2.5)
    assert features[0]["attributes"]["txt_col"] == "007"
    assert features[0]["attributes"]["small_col"] == 3
    assert features[1]["attributes"]["dbl_col"] == pytest.approx(1.4)
