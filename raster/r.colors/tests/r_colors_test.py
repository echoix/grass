import pytest


@pytest.mark.parametrize("color", ["viridis", "grey", "srtm_percent"])
def test_set_color_table(session_tools, color):
    """Check that we can set color table (smoke test)"""
    session_tools.r_mapcalc(expression="raster = row() + col()")
    session_tools.r_colors(map="raster", color=color)


@pytest.mark.parametrize("value", ["1", "1.5"])
def test_equalization_of_constant_map(session_tools, value):
    """Histogram equalization of a constant map keeps a usable color table"""
    session_tools.r_mapcalc(expression=f"constant = {value}")
    session_tools.r_colors(map="constant", color="grey", flags="e")
    rules = session_tools.r_colors_out(map="constant", format="json")
    assert [rule for rule in rules["table"] if rule["value"] == float(value)]
