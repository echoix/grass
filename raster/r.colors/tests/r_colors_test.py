import pytest


@pytest.mark.parametrize("color", ["viridis", "grey", "srtm_percent"])
def test_set_color_table(session_tools, color):
    """Check that we can set color table (smoke test)"""
    session_tools.r_mapcalc(expression="raster = row() + col()")
    session_tools.r_colors(map="raster", color=color)


@pytest.mark.parametrize("value", ["1", "1.5"])
def test_equalization_of_constant_map(session_tools, value):
    """Histogram equalization does not change the colors of a constant map"""
    session_tools.r_mapcalc(expression=f"constant = {value}")
    session_tools.r_colors(map="constant", color="grey")
    expected = session_tools.r_colors_out(map="constant", format="json").json
    session_tools.r_colors(map="constant", color="grey", flags="e")
    assert session_tools.r_colors_out(map="constant", format="json").json == expected


def test_equalization_of_constant_3d_map(session_tools):
    """r3.colors shares the code and keeps the colors of a constant 3D map"""
    session_tools.g_region(b=0, t=2, tbres=1)
    session_tools.r3_mapcalc(expression="constant = 1.5")
    session_tools.r3_colors(map="constant", color="grey")
    expected = session_tools.r3_colors_out(map="constant", format="json").json
    session_tools.r3_colors(map="constant", color="grey", flags="e")
    assert session_tools.r3_colors_out(map="constant", format="json").json == expected


@pytest.mark.parametrize("values", ["row() + col()", "row() + col() / 10."])
def test_equalization_of_series_starting_with_all_null_map(session_tools, values):
    """An all-NULL first map does not affect the equalization of the others"""
    session_tools.r_mapcalc(expression=f"data = {values}")
    cell_type = "double(null())" if "." in values else "null()"
    session_tools.r_mapcalc(expression=f"empty = {cell_type}")
    session_tools.r_colors(map="data", color="viridis", flags="e")
    expected = session_tools.r_colors_out(map="data", format="json").json
    session_tools.r_colors(map="empty,data", color="viridis", flags="e")
    assert session_tools.r_colors_out(map="data", format="json").json == expected


def test_equalization_of_3d_series_starting_with_all_null_map(session_tools):
    """r3.colors also ignores an all-NULL first map when equalizing a series"""
    session_tools.g_region(b=0, t=2, tbres=1)
    session_tools.r3_mapcalc(expression="data = row() + col() + depth()")
    session_tools.r3_mapcalc(expression="empty = null()")
    session_tools.r3_colors(map="data", color="viridis", flags="e")
    expected = session_tools.r3_colors_out(map="data", format="json").json
    session_tools.r3_colors(map="empty,data", color="viridis", flags="e")
    assert session_tools.r3_colors_out(map="data", format="json").json == expected
