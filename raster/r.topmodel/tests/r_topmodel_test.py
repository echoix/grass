# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests of r.topmodel"""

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


def run_topmodel(tools, tmp_path, newline):
    """Run r.topmodel on input files with the given line ending

    Returns the output without the comment lines, which include the run time.
    """
    for name, content in (
        ("parameters", PARAMETERS),
        ("topidxstats", TOPIDXSTATS),
        ("input", INPUT),
    ):
        # Write bytes to keep the line endings untouched on every platform.
        (tmp_path / f"{name}.txt").write_bytes(
            content.replace("\n", newline).encode("ascii")
        )
    output = tmp_path / f"output_{len(newline)}.txt"
    tools.r_topmodel(
        parameters=tmp_path / "parameters.txt",
        topidxstats=tmp_path / "topidxstats.txt",
        input=tmp_path / "input.txt",
        output=output,
    )
    # Not splitlines(), which would hide a stray carriage return.
    lines = output.read_bytes().decode("ascii").split("\n")
    return lines[0], [line for line in lines if not line.startswith("#")]


def test_crlf_line_endings(session_tools, tmp_path):
    """Input files with CRLF line endings give the same result as with LF"""
    name_lf, result_lf = run_topmodel(session_tools, tmp_path, "\n")
    name_crlf, result_crlf = run_topmodel(session_tools, tmp_path, "\r\n")
    assert name_lf == "# r.topmodel output file for Subcatchment 1"
    assert name_crlf == name_lf
    header = next(i for i, line in enumerate(result_lf) if "timestep  " in line)
    # One row for each of the five time steps in the input file.
    assert len([line for line in result_lf[header + 1 :] if line]) == 5
    assert result_crlf == result_lf
