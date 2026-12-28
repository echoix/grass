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


def test_long_value_is_not_split(session_tools):
    """The end of a long value was read as the color"""
    session_tools.r_mapcalc(expression="raster = row()")

    with pytest.raises(CalledModuleError):
        session_tools.r_colors(map="raster", rules=io.StringIO("1" * 79 + "red\n"))
