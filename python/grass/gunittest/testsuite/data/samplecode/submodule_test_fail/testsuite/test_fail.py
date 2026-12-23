# SPDX-FileCopyrightText: 2014-2021 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later

from grass.gunittest.case import TestCase
from grass.gunittest.main import test


class TestFail(TestCase):
    # pylint: disable=R0904

    def test_something(self):
        self.assertTrue(False)


if __name__ == "__main__":
    test()
