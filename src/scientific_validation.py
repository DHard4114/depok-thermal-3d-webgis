"""
Nama          : Daffa Hardhan
NPM           : 2306161763
Program Studi : Teknik Komputer, Departemen Teknik Elektro, FTUI
Mata Kuliah   : Teknologi Geospasial — Tugas Pengganti UAS (TPUAS)
Modul         : Validasi Ilmiah Lintas-Sensor, Multi-Temporal & Spatial CV (src/scientific_validation.py)

Modul ini saya bangun untuk menguji ketangguhan hasil analisis secara objektif:
1) Mengukur konsistensi harmonisasi lintas-sensor antara NDVI Sentinel-2C (10 m)
   dan Landsat 9 (30 m),
2) Mengevaluasi generalisasi spasial murni model ML melalui Spatial Block
   4-Kuadran Cross-Validation guna mengungkap dampak autokorelasi spasial,
3) Memverifikasi stabilitas pola SUHI dan efek pendinginan BGI pada tiga tanggal
   akuisisi bebas awan (0,00% AOI) lintas Landsat 8 dan Landsat 9.
"""

from __future__ import annotations

import json
from typing import Any

import numpy as np
import pandas as pd
import rasterio
from scipy.stats import pearsonr, spearmanr
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor

import config
from src.satellite_pipeline import _read_cog_to_grid, build_reference_grid, fetch_meteorological_context
from src.xai_model import FEATURE_COLS

MULTI_DATE_SCENES = [
    ("LC08_L2SP_122065_20260829_02_T1", "Landsat-8", "2026-08-29"),
    ("LC09_L2SP_122065_20260906_02_T1", "Landsat-9", "2026-09-06"),
    ("LC08_L2SP_122065_20261016_02_T1", "Landsat-8", "2026-10-16"),
]


def evaluate_cross_sensor_harmonization() -> dict[str, float]:
    """
    Saya membandingkan NDVI Sentinel-2C 10 m (diagregasi 3x3 ke grid 30 m)
    terhadap NDVI dan LST Landsat 9 30 m untuk menguji keselarasan lintas sensor.
    """
    with rasterio.open(config.PROCESSED_DIR / "depok_sentinel2_ndvi_10m.tif") as s2_src:
        s2_10m = s2_src.read(1)
    with rasterio.open(config.PROCESSED_DIR / "depok_ndvi.tif") as l9_src:
        l9_30m = l9_src.read(1)
    with rasterio.open(config.PROCESSED_DIR / "depok_lst_c.tif") as lst_src:
        l9_lst = lst_src.read(1)

    h, w = l9_30m.shape
    s2_30m = s2_10m.reshape(h, 3, w, 3).mean(axis=(1, 3))
    mask = np.isfinite(s2_30m) & np.isfinite(l9_30m) & np.isfinite(l9_lst)

    r_ndvi, _ = pearsonr(s2_30m[mask], l9_30m[mask])
    rho_ndvi, _ = spearmanr(s2_30m[mask], l9_30m[mask])
    rmse_ndvi = float(np.sqrt(mean_squared_error(l9_30m[mask], s2_30m[mask])))
    r_s2_lst, _ = pearsonr(s2_30m[mask], l9_lst[mask])
    rho_s2_lst, _ = spearmanr(s2_30m[mask], l9_lst[mask])

    return {
        "s2_vs_l9_ndvi_pearson_r": round(float(r_ndvi), 4),
        "s2_vs_l9_ndvi_spearman_rho": round(float(rho_ndvi), 4),
        "s2_vs_l9_ndvi_rmse": round(rmse_ndvi, 4),
        "s2_ndvi_vs_l9_lst_pearson_r": round(float(r_s2_lst), 4),
        "s2_ndvi_vs_l9_lst_spearman_rho": round(float(rho_s2_lst), 4),
    }


def evaluate_spatial_block_cv(df: pd.DataFrame) -> list[dict[str, Any]]:
    """
    Saya membagi AOI Depok menjadi 4 kuadran geografis (NW, NE, SW, SE) lalu
    menguji generalisasi spasial tiap model tanpa kebocoran piksel bertetangga.
    """
    work = df.copy()
    mid_r = work["row"].median()
    mid_c = work["col"].median()
    work["quadrant"] = (work["row"] >= mid_r).astype(int) * 2 + (work["col"] >= mid_c).astype(int)

    candidates = [
        ("OLS Linear Regression", LinearRegression()),
        ("Random Forest", RandomForestRegressor(n_estimators=180, max_depth=14, min_samples_leaf=4, random_state=config.RANDOM_STATE, n_jobs=-1)),
        ("XGBoost", XGBRegressor(n_estimators=220, max_depth=6, learning_rate=0.07, subsample=0.85, colsample_bytree=0.85, random_state=config.RANDOM_STATE, n_jobs=-1)),
    ]

    results = []
    for name, mdl in candidates:
        r2s, rmses, maes = [], [], []
        for q in range(4):
            tr = work[work["quadrant"] != q]
            te = work[work["quadrant"] == q]
            mdl.fit(tr[FEATURE_COLS], tr["LST_C"])
            pred = mdl.predict(te[FEATURE_COLS])
            r2s.append(r2_score(te["LST_C"], pred))
            rmses.append(float(np.sqrt(mean_squared_error(te["LST_C"], pred))))
            maes.append(float(mean_absolute_error(te["LST_C"], pred)))
        results.append({
            "Model": name,
            "Spatial_CV_R2": round(float(np.mean(r2s)), 4),
            "Spatial_CV_RMSE_C": round(float(np.mean(rmses)), 4),
            "Spatial_CV_MAE_C": round(float(np.mean(maes)), 4),
        })
    return results


def evaluate_multitemporal_stability(grid: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, float]]:
    """
    Saya mengecek konsistensi suhu permukaan, efek pendinginan BGI, dan konteks
    meteorologi Open-Meteo pada tiga tanggal akuisisi bebas awan 0,00% AOI.
    """
    with rasterio.open(config.PROCESSED_DIR / "depok_land_cover.tif") as lc_src:
        lc = lc_src.read(1).astype(np.int16)

    records = []
    lst_maps: dict[str, np.ndarray] = {}
    for sid, plat, dt in MULTI_DATE_SCENES:
        lwir = _read_cog_to_grid("landsat-c2-l2", sid, "lwir11", grid)
        lst_c = np.where(lwir > 0, lwir * config.LANDSAT_ST_SCALE + config.LANDSAT_ST_OFFSET - config.KELVIN_TO_CELSIUS, np.nan)
        lst_c = np.where((lst_c >= 20.0) & (lst_c <= 55.0), lst_c, np.nan)
        met = fetch_meteorological_context(dt)
        lst_maps[dt] = lst_c

        air_m = float(np.nanmean(lst_c[lc == 0]))
        veg_m = float(np.nanmean(lst_c[lc == 1]))
        urb_m = float(np.nanmean(lst_c[lc == 3]))
        records.append({
            "scene_id": sid,
            "platform": plat,
            "date": dt,
            "air_temp_10wib_c": met["air_temp_overpass_c"],
            "rh_10wib_pct": met["rh_overpass_pct"],
            "lst_mean_c": round(float(np.nanmean(lst_c)), 2),
            "lst_max_c": round(float(np.nanmax(lst_c)), 2),
            "lst_water_c": round(air_m, 2),
            "lst_veg_c": round(veg_m, 2),
            "lst_urban_c": round(urb_m, 2),
            "cooling_water_vs_urban_c": round(air_m - urb_m, 2),
            "cooling_veg_vs_urban_c": round(veg_m - urb_m, 2),
        })

    m_aug, m_sep, m_oct = lst_maps["2026-08-29"], lst_maps["2026-09-06"], lst_maps["2026-10-16"]
    ok = np.isfinite(m_aug) & np.isfinite(m_sep) & np.isfinite(m_oct)
    stability = {
        "2026-08-29_vs_2026-09-06": round(float(pearsonr(m_aug[ok], m_sep[ok])[0]), 4),
        "2026-09-06_vs_2026-10-16": round(float(pearsonr(m_sep[ok], m_oct[ok])[0]), 4),
        "2026-08-29_vs_2026-10-16": round(float(pearsonr(m_aug[ok], m_oct[ok])[0]), 4),
    }
    return records, stability


def run_all_scientific_validations() -> dict[str, Any]:
    """
    Saya menjalankan seluruh rangkaian uji validasi ilmiah tambahan lalu menyimpan
    hasilnya ke data/processed/scientific_validation.json agar siap disitasi makalah.
    """
    grid = build_reference_grid()
    df = pd.read_csv(config.PROCESSED_DIR / "depok_geospatial_dataset.csv")

    harmonization = evaluate_cross_sensor_harmonization()
    spatial_cv = evaluate_spatial_block_cv(df)
    multi_records, stability = evaluate_multitemporal_stability(grid)

    report = {
        "cross_sensor_harmonization": harmonization,
        "spatial_block_cv": spatial_cv,
        "multi_temporal_3dates": multi_records,
        "spatial_pattern_stability_r": stability,
    }
    out_path = config.PROCESSED_DIR / "scientific_validation.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[Validation] Laporan validasi ilmiah disimpan -> {out_path.name}")
    return report
