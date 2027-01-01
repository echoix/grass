import pytest

from grass.tools import ToolError, Tools


@pytest.mark.parametrize("expression", ["row() - 1.0", "1.0 - row()"])
def test_range_with_zero_is_rejected(session_tools: Tools, expression: str) -> None:
    """The logarithm of zero gave an invalid histogram index and a crash"""
    session_tools.r_mapcalc(expression=f"from_zero = {expression}")

    with pytest.raises(ToolError, match="range includes zero"):
        session_tools.r_colors(map="from_zero", color="grey", flags="eg")


@pytest.mark.parametrize("color", ["viridis", "grey", "srtm_percent"])
def test_set_color_table(session_tools, color):
    """Check that we can set color table (smoke test)"""
    session_tools.r_mapcalc(expression="raster = row() + col()")
    session_tools.r_colors(map="raster", color=color)
