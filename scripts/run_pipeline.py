"""
Nama          : Daffa Hardhan
NPM           : 2306161763
Program Studi : Teknik Komputer, Departemen Teknik Elektro, FTUI
Mata Kuliah   : Teknologi Geospasial — Tugas Pengganti UAS (TPUAS)
Modul         : Orkestrator Pipeline End-to-End (scripts/run_pipeline.py)

Skrip ini berfungsi murni sebagai orkestrator yang menghubungkan seluruh modul
di dalam paket src/ secara berurutan: akuisisi citra satelit, pengolahan DEM &
viewshed, morfologi 3D OSM, pemodelan Explainable AI, ekspor KMZ, serta grafik
publikasi 300 DPI.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

# Tambahkan root proyek ke sys.path agar modul dapat diimpor dari mana saja
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import config
from src.figure_builder import generate_all_publication_figures
from src.kmz_exporter import export_uhi_prism_kmz
from src.satellite_pipeline import (
    build_reference_grid,
    fetch_landsat_depok,
    fetch_meteorological_context,
    fetch_sentinel2_highres,
)
from src.terrain_engine import (
    compute_elevation_profile,
    compute_viewshed,
    fetch_copernicus_dem,
)
from src.urban_morphology import (
    compute_bgi_and_morphology_rasters,
    fetch_osm_buildings_depok,
)
from src.xai_model import (
    build_pixel_dataframe,
    simulate_bgi_mitigation,
    train_and_explain_models,
)


def main() -> None:
    """
    Saya menjalankan alur kerja geospasial lengkap dari hulu ke hilir lalu
    menyimpan seluruh ringkasan terverifikasi ke pipeline_summary.json.
    """
    print("=" * 68)
    print("DEPOK THERMAL-3D GEOSPATIAL PIPELINE — Daffa Hardhan (2306161763)")
    print("=" * 68)

    grid = build_reference_grid()
    print(f"[Grid] Dimensi AOI Depok: {grid['width']} x {grid['height']} sel ({grid['width']*grid['height']:,} piksel @ 30 m)")

    # 1. Data Satelit Riil & Validasi Cuaca (Bab 9, 10, 11, 12)
    landsat = fetch_landsat_depok(grid)
    sentinel2 = fetch_sentinel2_highres(grid)
    meteo = fetch_meteorological_context(landsat["meta"]["acquisition_date"])
    print(f"[Open-Meteo] Suhu udara Depok {meteo['date']} ({meteo['overpass_hour_wib']}): {meteo['air_temp_overpass_c']} C | RH: {meteo['rh_overpass_pct']}%")

    # 2. Data Terrain DEM, Hillshade, Profil & Viewshed (Bab 13)
    terrain = fetch_copernicus_dem(grid)
    profile = compute_elevation_profile(
        terrain["dem"],
        landsat["lst_c"],
        landsat["ndvi"],
        grid,
        start_latlon=config.LANDMARKS["Hutan Kota & Danau Kenanga UI"],
        end_latlon=config.LANDMARKS["Lembah Sungai Ciliwung (Kemiri Muka)"],
    )
    viewshed = compute_viewshed(
        terrain["dem"],
        grid,
        observer_latlon=config.LANDMARKS["Menara Sensor Mikroklimat (Rekomendasi UI)"],
        observer_height_m=15.0,
        max_radius_m=2200.0,
    )
    print(f"[Viewshed] Luas area terlihat dari Menara UI (15 m): {viewshed['visible_area_km2']} km2 ({viewshed['visibility_pct']}%)")

    # 3. Data Bangunan 3D OSM & Infrastruktur Biru-Hijau (Bab 9, 14)
    buildings = fetch_osm_buildings_depok()
    morph = compute_bgi_and_morphology_rasters(landsat["land_cover"], landsat["ndbi"], buildings, grid)

    # 4. Explainable Machine Learning & Simulator Mitigasi BGI (Bab 15)
    df = build_pixel_dataframe(landsat, terrain, morph, grid)
    xai = train_and_explain_models(df)
    sim_mod = simulate_bgi_mitigation(df, xai["best_model"], greening_pct=15.0, cool_roof_pct=15.0, water_buffer_reduction_pct=10.0)
    sim_amb = simulate_bgi_mitigation(df, xai["best_model"], greening_pct=30.0, cool_roof_pct=25.0, water_buffer_reduction_pct=20.0)
    print(f"[Simulasi Moderat] Penurunan LST urban: {sim_mod['mean_cooling_urban_c']:+.3f} C | Hotspot >=44C: {sim_mod['hotspots_extreme_before']} -> {sim_mod['hotspots_extreme_after']}")
    print(f"[Simulasi Ambisius] Penurunan LST urban: {sim_amb['mean_cooling_urban_c']:+.3f} C | Hotspot >=44C: {sim_amb['hotspots_extreme_before']} -> {sim_amb['hotspots_extreme_after']}")

    # 5. Ekspor 3D Prism Map KMZ untuk Google Earth Pro (Bab 14)
    kmz_file = export_uhi_prism_kmz(df)

    # 6. Simpan ringkasan statistik menyeluruh (JSON) untuk WebGIS & Makalah IEEE
    lc_stats = (
        df.groupby("LandCover_Label", as_index=False)
        .agg(
            pixel_count=("LST_C", "count"),
            lst_mean_c=("LST_C", "mean"),
            lst_std_c=("LST_C", "std"),
            lst_max_c=("LST_C", "max"),
            ndvi_mean=("NDVI", "mean"),
            ndbi_mean=("NDBI", "mean"),
        )
        .round(3)
        .to_dict(orient="records")
    )

    summary = {
        "author": "Daffa Hardhan (2306161763)",
        "aoi_bbox_wgs84": config.AOI_BBOX_WGS84,
        "valid_pixels": int(len(df)),
        "osm_buildings_count": len(buildings),
        "landsat": landsat["meta"],
        "sentinel2": sentinel2["meta"],
        "meteorology": meteo,
        "terrain": terrain["meta"],
        "profile_ui_to_ciliwung": {k: v for k, v in profile.items() if k not in ("distance_m", "elevation_m", "lst_c", "ndvi")},
        "viewshed": {k: v for k, v in viewshed.items() if k != "viewshed_mask"},
        "land_cover_stats": lc_stats,
        "xai": xai["report"],
        "simulation_moderate_15pct": {k: v for k, v in sim_mod.items() if not isinstance(v, np.ndarray)},
        "simulation_ambitious_30pct": {k: v for k, v in sim_amb.items() if not isinstance(v, np.ndarray)},
        "kmz_export": str(kmz_file.name),
    }
    with open(config.PROCESSED_DIR / "pipeline_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    with open(config.PROCESSED_DIR / "profile_ui_ciliwung.json", "w", encoding="utf-8") as f:
        json.dump(profile, f, indent=2)

    # 7. Bangkitkan 4 grafik publikasi 300 DPI lewat modul figure_builder
    generate_all_publication_figures(landsat, terrain, viewshed, profile, df, xai, sim_mod, sim_amb)
    print("\n[SELESAI] Seluruh pipeline riil Kota Depok rampung tanpa error!")


if __name__ == "__main__":
    main()
