# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the Reumann-Witkam simplification of v.generalize"""

import io


def test_reumann_keeps_corners(tools):
    """Corners far outside the threshold are kept"""
    square = "B 5\n 0 0\n 10 0\n 10 10\n 0 10\n 0 0\n"
    tools.v_in_ascii(
        input=io.StringIO(square), output="square", format="standard", flags="n"
    )

    tools.v_generalize(
        input="square", output="simplified", method="reumann", threshold=0.5
    )

    result = tools.v_out_ascii(input="simplified", format="standard", layer="-1")
    points = [line.split() for line in result.stdout.split("VERTI:\n")[1].splitlines()]
    assert points[1:] == [
        ["0", "0"],
        ["10", "0"],
        ["10", "10"],
        ["0", "10"],
        ["0", "0"],
    ]
