"""Temporary experiment: run r.texture repeatedly with different thread counts."""

import collections
import os
import subprocess

import grass.script as gs

gs.run_command("g.region", raster="lsat7_2002_80")
print("NUMBER_OF_PROCESSORS =", os.environ.get("NUMBER_OF_PROCESSORS"), flush=True)
# Bit 1 of the variant uses the thread number instead of row % nprocs, bit 2
# reports progress only from thread 0 and bit 4 does not report progress.
for variant in (0, 1, 2, 4, 3, 5):
    for nprocs in (2, 4):
        codes = collections.Counter()
        for _ in range(30):
            env = os.environ.copy()
            env["RTEX_VARIANT"] = str(variant)
            p = gs.start_command(
                "r.texture",
                input="lsat7_2002_80",
                output="tex",
                method="contrast",
                nprocs=nprocs,
                overwrite=True,
                env=env,
                stderr=subprocess.PIPE,
            )
            p.communicate()
            codes[p.returncode] += 1
        print(
            f"variant={variant} nprocs={nprocs} return codes: {dict(codes)}", flush=True
        )
