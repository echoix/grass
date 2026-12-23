# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the spill elevation of depressions in r.fill.dir"""

import heapq

import numpy as np

# Has a loop of more than two basins, each draining into the next one.
DEM = [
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


def test_basins_draining_in_a_loop(session_tools):
    """One run must fill every depression exactly up to its spill elevation"""
    elevation = np.array(DEM, dtype=float)
    rows, cols = elevation.shape
    session_tools.g_region(n=rows, s=0, w=0, e=cols, res=1)

    filled, _direction = session_tools.r_fill_dir(
        input=elevation, output=np.array, direction=np.array
    )

    np.testing.assert_array_equal(filled, minimum_fill(elevation))
