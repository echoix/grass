"""Temporary experiment: print the parts of the r.report JSON that the test checks."""

import json

import grass.script as gs

gs.run_command("g.region", raster="elevation")
out = gs.read_command(
    "r.report",
    map="towns,elevation",
    format="json",
    nsteps=2,
    units="miles,meters,kilometers,acres,hectares,cells,percent",
)
data = json.loads(out)
print("created:", data["created"])
print("project:", data["project"])
print("region:", data["region"])
print("maps:", data["maps"])
for c in data["categories"]:
    print(c["category"], repr(c["label"]), c["units"][:2])
    for s in c.get("categories", []):
        print("   ", s["category"], repr(s["label"]), s.get("range"), s["units"][:2])
