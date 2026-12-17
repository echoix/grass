"""Temporary experiment: run r.texture repeatedly with different thread counts."""

import collections
import os
import subprocess

subprocess.run(["g.region", "raster=lsat7_2002_80"], check=True)
print("OMP_NUM_THREADS =", os.environ.get("OMP_NUM_THREADS"), flush=True)
print("NUMBER_OF_PROCESSORS =", os.environ.get("NUMBER_OF_PROCESSORS"), flush=True)
for nprocs in (1, 2, 4, 0):
    for method in ("contrast", "moc2"):
        codes = collections.Counter()
        for _ in range(30):
            p = subprocess.run(
                [
                    "r.texture",
                    "input=lsat7_2002_80",
                    "output=tex",
                    f"method={method}",
                    f"nprocs={nprocs}",
                    "--o",
                ],
                capture_output=True,
                text=True,
            )
            codes[p.returncode] += 1
        print(
            f"nprocs={nprocs} method={method} return codes: {dict(codes)}", flush=True
        )
