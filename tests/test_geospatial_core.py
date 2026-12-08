"""
Nama          : Daffa Hardhan
NPM           : 2306161763
Program Studi : Teknik Komputer, Departemen Teknik Elektro, FTUI
Mata Kuliah   : Teknologi Geospasial — Tugas Pengganti UAS (TPUAS)
Modul         : Pengujian Otomatis Modul Inti & Integritas Artefak (tests/test_geospatial_core.py)

Skrip pengujian ini saya tulis memakai pustaka standar unittest untuk memastikan
fungsi-fungsi komputasi geospasial (grid UTM 48S, fisika lereng & hillshade DEM,
estimasi tinggi bangunan OSM, pemetaan warna termal, serta integritas berkas
keluaran riil Depok) berjalan akurat dan bebas regresi setelah refaktor.
"""

from __future__ import annotations

import json
import sys
import unittest
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import config
from src.kmz_exporter import _thermal_kml_color
from src.satellite_pipeline import build_reference_grid
from src.terrain_engine import compute_elevation_profile, compute_hillshade, compute_slope_and_aspect
from src.urban_morphology import _estimate_building_height_m
from ui.map_3d import thermal_rgb


class TestGeospatialCore(unittest.TestCase):
    """
    Saya mengelompokkan pengujian unit dan pengujian integritas hasil pipeline
    riil Kota Depok dalam satu suite terstruktur.
    """

    def test_reference_grid_utm48s(self) -> None:
        """Saya memastikan grid referensi AOI Depok berproyeksi UTM 48S dengan dimensi positif yang konsisten."""
        grid = build_reference_grid()
        self.assertEqual(grid["crs"], "EPSG:32748")
        self.assertEqual(grid["width"], 163)
        self.assertEqual(grid["height"], 173)

    def test_terrain_flat_surface_physics(self) -> None:
        """Saya memverifikasi bidang DEM datar menghasilkan kemiringan 0 derajat dan hillshade konstan."""
        flat_dem = np.full((15, 15), 75.0, dtype=np.float32)
        slope_deg, slope_pct, _ = compute_slope_and_aspect(flat_dem, 30.0)
        hs = compute_hillshade(flat_dem, 30.0, altitude_deg=45.0, azimuth_deg=315.0)
        self.assertAlmostEqual(float(np.max(slope_deg)), 0.0, places=4)
        self.assertAlmostEqual(float(np.max(slope_pct)), 0.0, places=4)
        self.assertTrue(np.allclose(hs, hs[0, 0], atol=1e-3))

    def test_elevation_profile_same_start_end_safe(self) -> None:
        """Saya memastikan compute_elevation_profile aman dari ZeroDivisionError saat titik awal dan akhir sama."""
        grid = build_reference_grid()
        dem = np.full((grid["height"], grid["width"]), 70.0, dtype=np.float32)
        lst = np.full((grid["height"], grid["width"]), 40.0, dtype=np.float32)
        ndvi = np.full((grid["height"], grid["width"]), 0.4, dtype=np.float32)
        pt = config.LANDMARKS["Hutan Kota & Danau Kenanga UI"]
        prof = compute_elevation_profile(dem, lst, ndvi, grid, pt, pt)
        self.assertEqual(prof["total_distance_km"], 0.0)
        self.assertEqual(prof["max_uphill_pct"], 0.0)
        self.assertEqual(prof["max_downhill_pct"], 0.0)

    def test_osm_height_estimation_priority(self) -> None:
        """Saya menguji prioritas estimasi tinggi bangunan OSM: height eksplisit > levels > fallback tipe bangunan."""
        self.assertAlmostEqual(_estimate_building_height_m({"height": "42 m", "building:levels": "3"}), 42.0)
        self.assertAlmostEqual(_estimate_building_height_m({"building:levels": "5"}), 17.0)
        self.assertAlmostEqual(_estimate_building_height_m({"building": "university"}), 14.0)

    def test_color_ramps_valid_bounds(self) -> None:
        """Saya memastikan fungsi warna KML (AABBGGRR) dan PyDeck RGBA selalu valid pada batas ekstrem."""
        kml_c = _thermal_kml_color(5.0, -2.0, 10.0)
        self.assertEqual(len(kml_c), 8)
        self.assertTrue(kml_c.startswith("cc"))
        rgba = thermal_rgb(44.5, 32.0, 50.0)
        self.assertEqual(len(rgba), 4)
        self.assertTrue(all(0 <= ch <= 255 for ch in rgba))

    def test_real_pipeline_artifacts_integrity(self) -> None:
        """Saya memverifikasi seluruh artefak riil pipeline (JSON, CSV, KMZ, 4 grafik 300 DPI) lengkap dan bersih NaN."""
        summary_path = config.PROCESSED_DIR / "pipeline_summary.json"
        self.assertTrue(summary_path.exists(), "pipeline_summary.json belum tersedia")
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        self.assertEqual(summary["landsat"]["aoi_cloud_cover_pct"], 0.0)
        self.assertEqual(summary["valid_pixels"], 28199)
        self.assertGreater(summary["osm_buildings_count"], 5000)

        df = pd.read_csv(config.PROCESSED_DIR / "depok_geospatial_dataset.csv")
        self.assertEqual(len(df), 28199)
        self.assertFalse(df["LST_C"].isna().any())

        kmz_path = config.EXPORT_DIR / "Depok_UHI_3D_Prism.kmz"
        self.assertTrue(kmz_path.exists())
        with zipfile.ZipFile(kmz_path, "r") as zf:
            self.assertIn("doc.kml", zf.namelist())

        for fig_name in (
            "fig01_multispectral_lst_depok.png",
            "fig02_terrain_viewshed_profile.png",
            "fig03_bgi_cooling_analysis.png",
            "fig04_xai_shap_and_simulation.png",
        ):
            self.assertTrue((config.FIGURES_DIR / fig_name).exists(), f"Gambar {fig_name} hilang")

        val_path = config.PROCESSED_DIR / "scientific_validation.json"
        self.assertTrue(val_path.exists(), "scientific_validation.json belum tersedia")
        val = json.loads(val_path.read_text(encoding="utf-8"))
        self.assertGreater(val["cross_sensor_harmonization"]["s2_vs_l9_ndvi_pearson_r"], 0.90)
        self.assertEqual(len(val["multi_temporal_3dates"]), 3)


if __name__ == "__main__":
    unittest.main()
