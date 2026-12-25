# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the spill elevation of depressions in r.fill.dir"""

import heapq

import numpy as np
import pytest

# Has a loop of more than two basins, each draining into the next one.
LOOP = [
    [9, 5, 9, 6, 3, 8, 6, 6, 5, 8],
    [4, 6, 2, 1, 1, 0, 5, 7, 1, 7],
    [9, 9, 4, 1, 1, 9, 2, 8, 0, 5],
    [3, 2, 9, 7, 8, 8, 0, 1, 8, 9],
    [2, 5, 8, 8, 9, 0, 8, 4, 6, 4],
    [7, 3, 9, 7, 7, 2, 1, 3, 8, 1],
    [7, 6, 6, 7, 5, 9, 4, 7, 1, 1],
    [6, 6, 3, 6, 6, 6, 2, 4, 0, 7],
    [9, 8, 5, 1, 9, 0, 2, 0, 4, 1],
]

# Has several pairs of basins which drain into each other, with one basin being
# part of more than one pair.
PAIRS = [
    [9, 9, 3, 0, 8, 7, 7, 8, 8, 9, 5, 5, 2, 0],
    [9, 4, 4, 9, 9, 7, 9, 1, 9, 6, 5, 9, 3, 1],
    [5, 0, 0, 6, 4, 5, 1, 5, 7, 4, 3, 0, 1, 4],
    [6, 6, 1, 7, 6, 0, 4, 4, 0, 4, 9, 1, 3, 4],
    [9, 9, 1, 4, 9, 2, 7, 6, 8, 0, 5, 7, 3, 4],
    [7, 1, 4, 5, 0, 8, 2, 6, 5, 8, 3, 3, 0, 7],
    [6, 1, 9, 1, 5, 1, 6, 2, 6, 5, 6, 2, 0, 9],
    [4, 5, 3, 1, 0, 5, 6, 2, 9, 6, 7, 6, 3, 7],
    [9, 1, 2, 3, 5, 5, 9, 0, 5, 5, 1, 1, 6, 4],
    [1, 5, 6, 0, 1, 1, 8, 1, 9, 3, 8, 4, 4, 7],
    [8, 2, 3, 6, 7, 5, 3, 4, 4, 2, 1, 6, 4, 4],
]


def minimum_fill(elevation):
    """Fill depressions up to their pour points (priority-flood algorithm)"""
    filled = elevation.copy()
    rows, cols = filled.shape
    queue = [
        (filled[i, j], i, j)
        for i in range(rows)
        for j in range(cols)
        if i in (0, rows - 1) or j in (0, cols - 1)
    ]
    heapq.heapify(queue)
    visited = {(i, j) for _, i, j in queue}
    while queue:
        level, i, j = heapq.heappop(queue)
        for y in range(max(i - 1, 0), min(i + 2, rows)):
            for x in range(max(j - 1, 0), min(j + 2, cols)):
                if (y, x) not in visited:
                    visited.add((y, x))
                    filled[y, x] = max(filled[y, x], level)
                    heapq.heappush(queue, (filled[y, x], y, x))
    return filled


@pytest.mark.parametrize("cell_type", ["float", "double"])
@pytest.mark.parametrize("dem", [LOOP, PAIRS], ids=["loop", "pairs"])
def test_connected_basins(session_tools, dem, cell_type):
    """One run must fill every depression exactly up to its spill elevation"""
    elevation = np.array(dem, dtype=float)
    rows, cols = elevation.shape
    session_tools.g_region(n=rows, s=0, w=0, e=cols, res=1)
    # FCELL or DCELL; a NumPy array passed directly is always imported as DCELL.
    session_tools.r_mapcalc_simple(
        expression=f"{cell_type}(A)", a=elevation, output="dem"
    )

    filled, _direction = session_tools.r_fill_dir(
        input="dem", output=np.array, direction=np.array
    )

    np.testing.assert_array_equal(filled, minimum_fill(elevation))


def test_many_basins(session_tools):
    """Over 2000 basins, enough to fill and enlarge the buffer of barriers"""
    size = 160
    rng = np.random.default_rng(0)
    elevation = rng.permutation(size * size).reshape(size, size) + 10.0
    # Pits of two cells, as single-cell pits are filled in an earlier step.
    elevation[1:-6:3, 1:-1:4] = 0
    elevation[1:-6:3, 2:-1:4] = 0
    # Drain the last rows to the south to keep them free of depressions.
    elevation[-4:] = np.array([[3], [2], [1], [0]])
    session_tools.g_region(n=size, s=0, w=0, e=size, res=1)

    filled, _direction = session_tools.r_fill_dir(
        input=elevation, output=np.array, direction=np.array
    )

    np.testing.assert_array_equal(filled, minimum_fill(elevation))


def test_nested_pit_with_negative_elevation(session_tools):
    """A nested pit below zero must be filled to the wall, not to INT_MAX"""
    session_tools.g_region(n=13, s=0, w=0, e=13, res=1)
    # A pit surrounded by a rim inside a larger basin, all of it negative.
    elevation = np.full((13, 13), -70)
    elevation[1:12, 1:12] = -100
    elevation[4:9, 4:9] = -90
    elevation[5:8, 5:8] = -99
    session_tools.r_mapcalc_simple(expression="int(A)", a=elevation, output="dem")

    session_tools.r_fill_dir(input="dem", output="filled", direction="direction")

    info = session_tools.r_info(map="filled", format="json", flags="r")
    assert (info["min"], info["max"]) == (-70, -70)
