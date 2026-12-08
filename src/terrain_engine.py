"""
Nama          : Daffa Hardhan
NPM           : 2306161763
Program Studi : Teknik Komputer, Departemen Teknik Elektro, FTUI
Mata Kuliah   : Teknologi Geospasial — Tugas Pengganti UAS (TPUAS)
Modul         : Analisis Medan Digital / Digital Terrain Modeling (Bab 13)

Modul ini saya buat untuk menarik data Digital Elevation Model (Copernicus DEM 30 m)
wilayah Kota Depok secara langsung dari Planetary Computer, lalu menghitung seluruh
produk analisis terrain utama di Bab 13: Kemiringan (Slope), Arah Hadap Lereng (Aspect),
Relief Berbayang (Hillshade), Profil Elevasi (Elevation Profile), serta Jarak Pandang
3D (Viewshed Line-of-Sight) untuk perencanaan lokasi sensor mikroklimat IoT.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from pyproj import Transformer

import config
from src.satellite_pipeline import _post_stac_search, _read_cog_to_grid, save_geotiff


def fetch_copernicus_dem(grid: dict[str, Any]) -> dict[str, Any]:
    """
    Saya mengunduh potongan Copernicus DEM GLO-30 (resolusi 30 meter) untuk Kota Depok
    dan memproyeksikannya tepat ke grid referensi UTM 48S agar sejajar dengan citra Landsat.
    """
    features = _post_stac_search({
        "collections": ["cop-dem-glo-30"],
        "bbox": config.AOI_BBOX_WGS84,
        "limit": 4,
    })
    if not features:
        raise RuntimeError("Tile Copernicus DEM 30 m untuk AOI Depok tidak ditemukan.")

    tile = features[0]
    print(f"[DEM] Tile terpilih: {tile['id']}")
    dem = _read_cog_to_grid("cop-dem-glo-30", tile["id"], "data", grid).astype(np.float32)

    slope_deg, slope_pct, aspect_deg = compute_slope_and_aspect(dem, config.TARGET_RES_M)
    hillshade = compute_hillshade(
        dem,
        config.TARGET_RES_M,
        altitude_deg=config.HILLSHADE_SUN_ALTITUDE_DEG,
        azimuth_deg=config.HILLSHADE_SUN_AZIMUTH_DEG,
    )

    for name, arr in [
        ("dem_elev_m", dem),
        ("slope_deg", slope_deg),
        ("aspect_deg", aspect_deg),
        ("hillshade", hillshade),
    ]:
        save_geotiff(arr, config.PROCESSED_DIR / f"depok_{name}.tif", grid)

    return {
        "meta": {
            "tile_id": tile["id"],
            "resolution_m": 30,
            "elev_min_m": round(float(np.nanmin(dem)), 2),
            "elev_mean_m": round(float(np.nanmean(dem)), 2),
            "elev_max_m": round(float(np.nanmax(dem)), 2),
            "slope_mean_deg": round(float(np.nanmean(slope_deg)), 2),
            "slope_max_deg": round(float(np.nanmax(slope_deg)), 2),
        },
        "dem": dem,
        "slope_deg": slope_deg,
        "slope_pct": slope_pct,
        "aspect_deg": aspect_deg,
        "hillshade": hillshade,
    }


def compute_slope_and_aspect(dem: np.ndarray, cell_size_m: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Saya menghitung gradien permukaan dz/dx dan dz/dy menggunakan metode beda hingga
    (finite difference) untuk memperoleh kemiringan lereng dalam derajat dan persen
    serta arah hadap lereng (aspect) searah jarum jam dari utara (0-360 derajat).
    """
    dz_dy, dz_dx = np.gradient(dem, cell_size_m)
    # Tanda dz_dy dibalik karena indeks baris raster bertambah ke selatan
    dz_dy = -dz_dy

    slope_rad = np.arctan(np.hypot(dz_dx, dz_dy))
    slope_deg = np.degrees(slope_rad).astype(np.float32)
    slope_pct = (np.tan(slope_rad) * 100.0).astype(np.float32)

    # Arah hadap lereng: 0 = Utara, 90 = Timur, 180 = Selatan, 270 = Barat
    aspect_rad = np.arctan2(-dz_dx, -dz_dy)
    aspect_deg = (np.degrees(aspect_rad) + 360.0) % 360.0
    aspect_deg = aspect_deg.astype(np.float32)
    return slope_deg, slope_pct, aspect_deg


def compute_hillshade(
    dem: np.ndarray,
    cell_size_m: float,
    altitude_deg: float = 45.0,
    azimuth_deg: float = 315.0,
) -> np.ndarray:
    """
    Saya mensimulasikan pencahayaan matahari (Hillshade) sesuai Bab 13 dengan
    parameter sudut ketinggian matahari (Sun Altitude) dan arah datang sinar
    (Sun Azimuth) untuk menonjolkan kontur lembah Sungai Ciliwung dan Situ UI.
    """
    dz_dy, dz_dx = np.gradient(dem, cell_size_m)
    slope = np.arctan(np.hypot(dz_dx, dz_dy))
    aspect = np.arctan2(-dz_dx, dz_dy)

    zenith_rad = math.radians(90.0 - altitude_deg)
    azimuth_rad = math.radians((360.0 - azimuth_deg + 90.0) % 360.0)

    hs = (
        np.cos(zenith_rad) * np.cos(slope)
        + np.sin(zenith_rad) * np.sin(slope) * np.cos(azimuth_rad - aspect)
    )
    return np.clip(hs * 255.0, 0.0, 255.0).astype(np.float32)


def compute_elevation_profile(
    dem: np.ndarray,
    lst_c: np.ndarray,
    ndvi: np.ndarray,
    grid: dict[str, Any],
    start_latlon: tuple[float, float],
    end_latlon: tuple[float, float],
    n_samples: int = 120,
) -> dict[str, Any]:
    """
    Saya membuat transek profil elevasi beserta profil suhu permukaan (LST) dan NDVI
    antar dua titik koordinat untuk mengamati langsung hubungan topografi lembah dan
    tutupan lahan terhadap perubahan suhu (Bab 13).
    """
    transformer = Transformer.from_crs("EPSG:4326", config.TARGET_CRS, always_xy=True)
    x0, y0 = transformer.transform(start_latlon[1], start_latlon[0])
    x1, y1 = transformer.transform(end_latlon[1], end_latlon[0])

    xs = np.linspace(x0, x1, n_samples)
    ys = np.linspace(y0, y1, n_samples)
    total_dist_m = math.hypot(x1 - x0, y1 - y0)
    dists_m = np.linspace(0.0, total_dist_m, n_samples)

    inv_t = ~grid["transform"]
    elevs, temps, ndvis = [], [], []
    h, w = dem.shape

    for x, y in zip(xs, ys):
        col_f, row_f = inv_t * (x, y)
        r = int(np.clip(round(row_f), 0, h - 1))
        c = int(np.clip(round(col_f), 0, w - 1))
        elevs.append(float(dem[r, c]))
        temps.append(float(lst_c[r, c]) if np.isfinite(lst_c[r, c]) else None)
        ndvis.append(float(ndvi[r, c]) if np.isfinite(ndvi[r, c]) else None)

    step_m = total_dist_m / max(n_samples - 1, 1)
    if step_m <= 1e-9:
        slopes_pct = [0.0] * max(len(elevs) - 1, 0)
    else:
        slopes_pct = [
            ((elevs[i + 1] - elevs[i]) / step_m) * 100.0
            for i in range(len(elevs) - 1)
        ]
    up = [s for s in slopes_pct if s > 0]
    dn = [s for s in slopes_pct if s < 0]

    return {
        "distance_m": [round(d, 1) for d in dists_m],
        "elevation_m": [round(e, 2) for e in elevs],
        "lst_c": [round(t, 2) if t is not None else None for t in temps],
        "ndvi": [round(v, 3) if v is not None else None for v in ndvis],
        "total_distance_km": round(total_dist_m / 1000.0, 3),
        "max_uphill_pct": round(max(up), 2) if up else 0.0,
        "max_downhill_pct": round(min(dn), 2) if dn else 0.0,
        "avg_uphill_pct": round(float(np.mean(up)), 2) if up else 0.0,
        "avg_downhill_pct": round(float(np.mean(dn)), 2) if dn else 0.0,
    }


def compute_viewshed(
    dem: np.ndarray,
    grid: dict[str, Any],
    observer_latlon: tuple[float, float],
    observer_height_m: float = 15.0,
    target_offset_m: float = 1.5,
    max_radius_m: float = 2500.0,
    save_output: bool = True,
) -> dict[str, Any]:
    """
    Saya menghitung peta jarak pandang 3D (Viewshed Line-of-Sight) dari satu titik
    menara pengamat/sensor mikroklimat untuk menentukan sel mana yang terlihat langsung
    dan mana yang terhalang kontur tanah (Bab 13).
    """
    transformer = Transformer.from_crs("EPSG:4326", config.TARGET_CRS, always_xy=True)
    ox, oy = transformer.transform(observer_latlon[1], observer_latlon[0])
    inv_t = ~grid["transform"]
    col_f, row_f = inv_t * (ox, oy)
    h, w = dem.shape
    orow = int(np.clip(round(row_f), 0, h - 1))
    ocol = int(np.clip(round(col_f), 0, w - 1))
    oz = float(dem[orow, ocol]) + observer_height_m

    visible = np.zeros((h, w), dtype=np.uint8)
    max_cells = int(max_radius_m / config.TARGET_RES_M)

    # Sapuan garis pandang (ray-casting) pada seluruh sel dalam radius pengamatan
    r_min, r_max = max(0, orow - max_cells), min(h, orow + max_cells + 1)
    c_min, c_max = max(0, ocol - max_cells), min(w, ocol + max_cells + 1)

    for r in range(r_min, r_max):
        for c in range(c_min, c_max):
            dr = r - orow
            dc = c - ocol
            dist_cells = math.hypot(dr, dc)
            if dist_cells == 0:
                visible[r, c] = 1
                continue
            if dist_cells > max_cells:
                continue

            tz = float(dem[r, c]) + target_offset_m
            n_steps = max(2, int(dist_cells))
            blocked = False
            for s in range(1, n_steps):
                frac = s / n_steps
                sr = int(round(orow + frac * dr))
                sc = int(round(ocol + frac * dc))
                los_z = oz + frac * (tz - oz)
                if float(dem[sr, sc]) > los_z:
                    blocked = True
                    break
            if not blocked:
                visible[r, c] = 1

    in_radius_cells = 0
    for r in range(r_min, r_max):
        for c in range(c_min, c_max):
            if math.hypot(r - orow, c - ocol) <= max_cells:
                in_radius_cells += 1

    vis_count = int(visible.sum())
    vis_pct = (vis_count / max(in_radius_cells, 1)) * 100.0
    if save_output:
        save_geotiff(visible.astype(np.float32), config.PROCESSED_DIR / "depok_viewshed.tif", grid)

    return {
        "observer_latlon": observer_latlon,
        "observer_ground_elev_m": round(float(dem[orow, ocol]), 2),
        "observer_height_m": observer_height_m,
        "radius_m": max_radius_m,
        "visible_cells": vis_count,
        "visible_area_km2": round(vis_count * (config.TARGET_RES_M ** 2) / 1e6, 3),
        "visibility_pct": round(vis_pct, 2),
        "viewshed_mask": visible,
    }
