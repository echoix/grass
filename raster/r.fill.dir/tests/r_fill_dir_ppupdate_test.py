# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Test the basin filling step of r.fill.dir"""

import heapq

import numpy as np

# Has pairs of basins which drain into each other, with one basin whose pour
# point is swapped being part of a later pair too.
DEM = [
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


def test_basins_draining_into_each_other(session_tools):
    """Every depression must be filled exactly up to its pour point"""
    elevation = np.array(DEM, dtype=float)
    rows, cols = elevation.shape
    session_tools.g_region(n=rows, s=0, w=0, e=cols, res=1)

    filled, _direction = session_tools.r_fill_dir(
        input=elevation, output=np.array, direction=np.array
    )

    np.testing.assert_array_equal(filled, minimum_fill(elevation))
