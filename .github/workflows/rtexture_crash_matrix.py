"""Temporary experiment: run r.texture repeatedly with different thread counts."""

import collections
import os
import subprocess

import grass.script as gs

gs.run_command("g.region", raster="lsat7_2002_80")
print("OMP_NUM_THREADS =", os.environ.get("OMP_NUM_THREADS"), flush=True)
print("NUMBER_OF_PROCESSORS =", os.environ.get("NUMBER_OF_PROCESSORS"), flush=True)
for nprocs in (1, 2, 4, 0):
    for method in ("contrast", "moc2"):
        codes = collections.Counter()
        for _ in range(30):
            p = gs.start_command(
                "r.texture",
                input="lsat7_2002_80",
                output="tex",
                method=method,
                nprocs=nprocs,
                overwrite=True,
                stderr=subprocess.PIPE,
            )
            p.communicate()
            codes[p.returncode] += 1
        print(
            f"nprocs={nprocs} method={method} return codes: {dict(codes)}", flush=True
        )
