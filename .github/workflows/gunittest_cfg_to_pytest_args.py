# SPDX-FileCopyrightText: 2026 GRASS Development Team
# SPDX-License-Identifier: GPL-2.0-or-later
"""Print the files excluded by a gunittest config as pytest --ignore arguments

Usage: python gunittest_cfg_to_pytest_args.py CONFIG > pytest_args_ignore.txt

The output is meant to be used as a pytest argument file (@pytest_args_ignore.txt)
so that the files disabled for the gunittest runner are not run by pytest either.
It is run from the top of the source tree, like the runner.
"""

import configparser
import glob
import sys

config = configparser.ConfigParser()
config.read(sys.argv[1])
for pattern in config["gunittest"]["exclude"].split():
    for path in glob.glob(pattern):
        print(f"--ignore={path}")
