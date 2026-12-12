"""Test of r.out.gdal
@author Luís Moreira de Sousa
"""

from pathlib import Path
from grass.gunittest.case import TestCase


class TestOgrExport(TestCase):
    # Raster map in NC test dataset
    test_map = "boundary_county_500m"

    # Result of import tests
    temp_import = "test_gdal_import_map"

    @classmethod
    def setUpClass(cls):
        """Use temporary region settings"""
        cls.use_temp_region()
        cls.runModule("g.region", raster=cls.test_map)

    @classmethod
    def tearDownClass(cls):
        """!Remove the temporary region"""
        cls.del_temp_region()

    def tearDown(self):
        self.runModule(
            "g.remove", type="raster", flags="f", pattern=f"{self.temp_import}*"
        )
        for p in Path().glob(f"{self.test_map}*"):
            p.unlink()

    def test_gpkg_format(self):
        """Tests output to GeoPackage format"""

        self.assertModule(
            "r.out.gdal",
            "Export to GeoPackage Format",
            input=self.test_map,
            output=f"{self.test_map}.gpkg",
            format="GPKG",
            type="Int16",
            flags="f",
        )

        # Import back to verify
        self.runModule(
            "r.in.gdal",
            input=f"{self.test_map}.gpkg",
            output=self.temp_import,
        )

        self.assertRastersNoDifference(
            actual=self.temp_import, reference=self.test_map, precision=0
        )

    def test_gtiff_format(self):
        """Tests output to GeoTiff format"""

        self.assertModule(
            "r.out.gdal",
            "Export to GeoTiff Format",
            input=self.test_map,
            output=f"{self.test_map}.gtiff",
            format="GTiff",
            type="Int16",
            flags="fc",
        )

        # Import back to verify
        self.runModule(
            "r.in.gdal",
            input=f"{self.test_map}.gtiff",
            output=self.temp_import,
        )

        self.assertRastersNoDifference(
            actual=self.temp_import, reference=self.test_map, precision=0
        )


if __name__ == "__main__":
    from grass.gunittest.main import test

    test()
