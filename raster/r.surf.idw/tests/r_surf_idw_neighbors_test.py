# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for the nearest point search of r.surf.idw"""

import numpy as np
import pytest

import grass.script.array as garray
from grass.tools import Tools

SIZE = 30


def idw(data: np.ndarray, npoints: int) -> tuple[np.ndarray, np.ndarray]:
    """Interpolate by computing the distance to every data cell.

    Returns the result and a mask of the cells where it is well defined,
    that is, where no tie decides which point is the last neighbor.
    """
    points = np.argwhere(data >= 0)
    values = data[data >= 0]
    result = data.copy()
    defined = np.ones(data.shape, dtype=bool)
    for cell in np.argwhere(data < 0):
        distances = ((points - cell) ** 2).sum(axis=1)
        order = np.argsort(distances, kind="stable")
        nearest = order[:npoints]
        if npoints < len(order):
            defined[tuple(cell)] = distances[nearest[-1]] < distances[order[npoints]]
        weights = 1 / distances[nearest]
        value = (values[nearest] * weights).sum() / weights.sum()
        if abs(value % 1 - 0.5) < 1e-9:  # Rounding depends on summation order.
            defined[tuple(cell)] = False
        result[tuple(cell)] = int(value + 0.5)
    return result, defined


@pytest.mark.parametrize(("percent", "npoints"), [(1, 2), (2, 12), (7, 12), (30, 5)])
def test_matches_direct_calculation(
    session_tools: Tools, session_in_mapset, percent: int, npoints: int
) -> None:
    """Sparse data used to give values computed from too few or wrong points"""
    session_tools.g_region(s=0, n=SIZE, w=0, e=SIZE, res=1)
    session_tools.r_mapcalc(
        expression=f"points = if(rand(0, 100) < {percent}, rand(0, 1000), null())",
        seed=1,
    )
    session_tools.r_surf_idw(input="points", output="result", npoints=npoints)

    env = session_in_mapset.env
    expected, defined = idw(np.array(garray.array("points", null=-1, env=env)), npoints)
    result = np.array(garray.array("result", env=env))
    np.testing.assert_array_equal(result[defined], expected[defined])


def test_nearer_row_on_the_other_side(session_tools: Tools, session_in_mapset) -> None:
    """A far first row does not end the search of the nearer rows beyond it"""
    session_tools.g_region(s=0, n=6, w=0, e=3, res=1)
    session_tools.r_mapcalc(
        expression="points = if(row() == 1, 0, if(row() == 6, 100, null()))"
    )
    session_tools.r_surf_idw(input="points", output="result", npoints=3)

    env = session_in_mapset.env
    assert garray.array("result", env=env)[1, 0] == 0
