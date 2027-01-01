# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of how r.topmodel reads its input files"""

PARAMETERS = """\
# Subcatchment name
Subcatchment 1

# A [m^2]
3.31697E+07
# qs0 [m/h]
0.000075
# lnTe [ln(m^2/h)]
4.
# m [m]
0.0125
# Sr0 [m]
0.0025
# Srmax [m]
0.041
# td [h]
60.
# vch [m/h]
20000.
# vr [m/h]
10000.
# infex
0
# K0 [m/h]
2.
# psi [m]
0.1
# dtheta
0.1

#   d  Ad_r
    0   0.0
 1000   0.2
 2000   0.4
 3000   0.6
 4000   0.8
 5000   1.0
"""

TOPIDXSTATS = """\
# atb  Aatb_r
5.0  0.3
7.0  0.5
9.0  0.2
"""

INPUT = """\
# dt [h]
24

# R [m/dt]  Ep [m/dt]
0.000033  0.000000
0.000053  0.011938
0.004821  0.000000
0.002000  0.001000
0.000000  0.003000
"""


def run_topmodel(tools, tmp_path, comment):
    """Run r.topmodel with a comment at the start of each input file

    Returns the output without the comment lines, which include the run time.
    """
    for name, content in (
        ("parameters", PARAMETERS),
        ("topidxstats", TOPIDXSTATS),
        ("input", INPUT),
    ):
        (tmp_path / f"{name}.txt").write_text(f"# {comment}\n{content}")
    output = tmp_path / "output.txt"
    tools.r_topmodel(
        parameters=tmp_path / "parameters.txt",
        topidxstats=tmp_path / "topidxstats.txt",
        input=tmp_path / "input.txt",
        output=output,
        overwrite=True,
    )
    return [line for line in output.read_text().split("\n") if not line.startswith("#")]


def test_line_longer_than_the_buffer(session_tools, tmp_path):
    """A very long comment line must not overflow the line buffer"""
    expected = run_topmodel(session_tools, tmp_path, "short")
    # The rest of the line looks like data, so it changes the result if it is read.
    assert run_topmodel(session_tools, tmp_path, "1 2 " * 1250) == expected
