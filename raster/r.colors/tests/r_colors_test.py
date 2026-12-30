import io

import pytest

from grass.exceptions import CalledModuleError


@pytest.mark.parametrize("color", ["viridis", "grey", "srtm_percent"])
def test_set_color_table(session_tools, color):
    """Check that we can set color table (smoke test)"""
    session_tools.r_mapcalc(expression="raster = row() + col()")
    session_tools.r_colors(map="raster", color=color)


def test_long_rule_is_rejected(session_tools):
    """A rule with a long value overran the buffers of the parser"""
    session_tools.r_mapcalc(expression="raster = row()")

    with pytest.raises(CalledModuleError, match="bad rule"):
        session_tools.r_colors(
            map="raster", rules=io.StringIO("1" * 500 + " " + "red" * 200 + "\n")
        )


def test_long_value_is_read_whole(session_tools):
    """A valid value longer than the old 80 byte buffer is accepted"""
    session_tools.r_mapcalc(expression="raster = row()")
    session_tools.r_colors(
        map="raster", rules=io.StringIO("0.1" + "0" * 400 + " red\n")
    )
    rules = session_tools.r_colors_out(map="raster", rules="-").text

    assert rules.splitlines()[0] == "0.1 255:0:0"
