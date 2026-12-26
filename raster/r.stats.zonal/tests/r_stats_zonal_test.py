# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

"""Tests for r.stats.zonal"""

import pytest


def test_kurtosis_methods_agree(session_tools):
    """The one-pass kurtosis gives the same result as the two-pass one"""
    session_tools.r_mapcalc(expression="base = 1")
    session_tools.r_mapcalc(expression="cover = row() * col()")
    results = {}
    for method in ("kurtosis", "kurtosis2"):
        session_tools.r_stats_zonal(
            base="base", cover="cover", method=method, output=method
        )
        results[method] = session_tools.r_univar(map=method, format="json")["mean"]
    assert results["kurtosis"] == pytest.approx(results["kurtosis2"])
