# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the Reumann-Witkam simplification of v.generalize"""

import io


def reumann(tools, feature, **kwargs):
    """Return the vertices of the simplified line or boundary"""
    tools.v_in_ascii(
        input=io.StringIO(feature), output="input", format="standard", flags="n"
    )
    tools.v_generalize(
        input="input", output="output", method="reumann", threshold=0.5, **kwargs
    )
    result = tools.v_out_ascii(input="output", format="standard", layer="-1")
    lines = result.stdout.split("VERTI:")[1].splitlines()
    # Windows output may contain blank lines. The first line is the feature type.
    return [line.split() for line in lines if line.strip()][1:]


def test_reumann_keeps_corners(tools):
    """Corners are kept and vertices within the threshold are removed"""
    square = "B 7\n 0 0\n 3 0.1\n 7 0\n 10 0\n 10 10\n 0 10\n 0 0\n"

    assert reumann(tools, square) == [
        ["0", "0"],
        ["10", "0"],
        ["10", "10"],
        ["0", "10"],
        ["0", "0"],
    ]


def test_reumann_iterations_after_spur(tools):
    """A spur back to the first point does not break the next iteration"""
    line = "L 7\n 0 0\n 10 0\n 0 0\n 0 10\n 10 10\n 10 20\n 20 20\n"

    assert reumann(tools, line, iterations=2) == [
        ["0", "0"],
        ["0", "10"],
        ["10", "10"],
        ["10", "20"],
        ["20", "20"],
    ]
