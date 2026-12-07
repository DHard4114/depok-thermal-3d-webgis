"""
Nama          : Daffa Hardhan
NPM           : 2306161763
Program Studi : Teknik Komputer, Departemen Teknik Elektro, FTUI
Mata Kuliah   : Teknologi Geospasial — Tugas Pengganti UAS (TPUAS)
Modul         : Pemodelan Explainable Machine Learning & Simulator BGI (Bab 15)

Modul ini saya rancang untuk menutup celah riset Scopus AI terkait keterbatasan
analitik lanjutan pada studi UHI tropis. Saya membandingkan tiga algoritma regresi
(OLS Linear, Random Forest, dan XGBoost) dengan validasi silang 5-Fold, menghitung
kontribusi fisik tiap variabel pemicu panas memakai TreeSHAP, serta menyediakan
mesin simulasi skenario mitigasi Blue-Green Infrastructure (what-if analysis).
"""

from __future__ import annotations

import json
import pickle
from typing import Any

import numpy as np
import pandas as pd
import shap
from pyproj import Transformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, cross_validate
from xgboost import XGBRegressor

import config

FEATURE_COLS = [
    "NDVI",
    "NDBI",
    "NDWI",
    "Elevation_m",
    "Slope_deg",
    "Aspect_sin",
    "Aspect_cos",
    "Dist_Blue_m",
    "Dist_Green_m",
    "Urban_Intensity",
]

FEATURE_LABELS_ID = {
    "NDVI": "Indeks Vegetasi (NDVI)",
    "NDBI": "Indeks Terbangun (NDBI)",
    "NDWI": "Indeks Badan Air (NDWI)",
    "Elevation_m": "Elevasi DEM (m)",
    "Slope_deg": "Kemiringan Lereng (deg)",
    "Aspect_sin": "Arah Lereng Timur-Barat (sin)",
    "Aspect_cos": "Arah Lereng Utara-Selatan (cos)",
    "Dist_Blue_m": "Jarak ke Badan Air (m)",
    "Dist_Green_m": "Jarak ke Vegetasi Rapat (m)",
    "Urban_Intensity": "Intensitas Urban & Bangunan",
}


def build_pixel_dataframe(
    landsat: dict[str, Any],
    terrain: dict[str, Any],
    morph: dict[str, np.ndarray],
    grid: dict[str, Any],
) -> pd.DataFrame:
    """
    Saya menyusun seluruh piksel raster valid (resolusi 30 m) di wilayah kajian Depok
    menjadi tabel geospasial terstruktur lengkap dengan koordinat lintang-bujur WGS84,
    seluruh fitur spektral, fitur terrain DEM, jarak BGI, dan target suhu LST.
    """
    h, w = landsat["lst_c"].shape
    rows, cols = np.meshgrid(np.arange(h), np.arange(w), indexing="ij")
    xs, ys = grid["transform"] * (cols + 0.5, rows + 0.5)

    to_wgs = Transformer.from_crs(config.TARGET_CRS, "EPSG:4326", always_xy=True)
    lons, lats = to_wgs.transform(xs, ys)

    aspect_rad = np.radians(terrain["aspect_deg"])
    df = pd.DataFrame({
        "row": rows.ravel(),
        "col": cols.ravel(),
        "lon": lons.ravel(),
        "lat": lats.ravel(),
        "LST_C": landsat["lst_c"].ravel(),
        "SUHII_C": landsat["suhii"].ravel(),
        "LandCover": landsat["land_cover"].ravel(),
        "NDVI": landsat["ndvi"].ravel(),
        "NDBI": landsat["ndbi"].ravel(),
        "NDWI": landsat["ndwi"].ravel(),
        "Elevation_m": terrain["dem"].ravel(),
        "Slope_deg": terrain["slope_deg"].ravel(),
        "Aspect_deg": terrain["aspect_deg"].ravel(),
        "Aspect_sin": np.sin(aspect_rad).ravel(),
        "Aspect_cos": np.cos(aspect_rad).ravel(),
        "Dist_Blue_m": morph["dist_blue_m"].ravel(),
        "Dist_Green_m": morph["dist_green_m"].ravel(),
        "OSM_Height_m": morph["osm_height_m"].ravel(),
        "Urban_Intensity": morph["urban_intensity"].ravel(),
    })

    # Saya membuang piksel yang memiliki nilai NaN/inf agar pelatihan model bersih
    df = df.replace([np.inf, -np.inf], np.nan).dropna(subset=["LST_C"] + FEATURE_COLS).reset_index(drop=True)

    lc_map = {0: "Badan Air (Blue)", 1: "Vegetasi Rapat (Green)", 2: "Lahan Terbuka / Campuran", 3: "Kawasan Terbangun"}
    df["LandCover_Label"] = df["LandCover"].map(lc_map)

    out_csv = config.PROCESSED_DIR / "depok_geospatial_dataset.csv"
    df.to_csv(out_csv, index=False)
    print(f"[Dataset] Total piksel valid siap olah: {len(df):,} sel (30 m x 30 m) -> {out_csv.name}")
    return df


def train_and_explain_models(df: pd.DataFrame) -> dict[str, Any]:
    """
    Saya melatih dan membandingkan performa OLS, Random Forest, dan XGBoost melalui
    5-Fold Cross-Validation, lalu mengekstrak nilai TreeSHAP pada model terbaik untuk
    menjelaskan besar pengaruh setiap variabel fisik terhadap suhu permukaan (LST).
    """
    X = df[FEATURE_COLS]
    y = df["LST_C"]

    models = {
        "OLS Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(
            n_estimators=180,
            max_depth=14,
            min_samples_leaf=4,
            random_state=config.RANDOM_STATE,
            n_jobs=-1,
        ),
        "XGBoost": XGBRegressor(
            n_estimators=220,
            max_depth=6,
            learning_rate=0.07,
            subsample=0.85,
            colsample_bytree=0.85,
            random_state=config.RANDOM_STATE,
            n_jobs=-1,
        ),
    }

    kf = KFold(n_splits=config.CV_FOLDS, shuffle=True, random_state=config.RANDOM_STATE)
    cv_summary = []
    fitted_models = {}

    for name, mdl in models.items():
        scores = cross_validate(
            mdl,
            X,
            y,
            cv=kf,
            scoring=("r2", "neg_root_mean_squared_error", "neg_mean_absolute_error"),
            n_jobs=-1,
        )
        r2_mean = float(np.mean(scores["test_r2"]))
        rmse_mean = float(-np.mean(scores["test_neg_root_mean_squared_error"]))
        mae_mean = float(-np.mean(scores["test_neg_mean_absolute_error"]))
        cv_summary.append({
            "Model": name,
            "CV_R2": round(r2_mean, 4),
            "CV_RMSE_C": round(rmse_mean, 4),
            "CV_MAE_C": round(mae_mean, 4),
        })
        mdl.fit(X, y)
        fitted_models[name] = mdl
        print(f"[XAI CV] {name:22s} | R2 = {r2_mean:.4f} | RMSE = {rmse_mean:.3f} C | MAE = {mae_mean:.3f} C")

    # Pilih model terbaik berdasarkan CV R2 tertinggi
    best_row = max(cv_summary, key=lambda r: r["CV_R2"])
    best_name = best_row["Model"]
    best_model = fitted_models[best_name]

    # Hitung TreeSHAP pada sampel representatif (2.000 piksel) untuk kecepatan & akurasi tinggi
    sample_n = min(2000, len(X))
    X_sample = X.sample(n=sample_n, random_state=config.RANDOM_STATE)
    explainer = shap.TreeExplainer(best_model)
    shap_values = explainer.shap_values(X_sample)
    mean_abs_shap = np.mean(np.abs(shap_values), axis=0)

    shap_ranking = []
    for col, imp in sorted(zip(FEATURE_COLS, mean_abs_shap), key=lambda z: z[1], reverse=True):
        # Hitung korelasi arah (positif = memanaskan, negatif = mendinginkan)
        corr = float(np.corrcoef(X_sample[col].values, shap_values[:, FEATURE_COLS.index(col)])[0, 1])
        shap_ranking.append({
            "feature": col,
            "label": FEATURE_LABELS_ID[col],
            "mean_abs_shap_c": round(float(imp), 4),
            "direction": "Memanaskan (+)" if corr >= 0 else "Mendinginkan (-)",
            "corr_with_shap": round(corr, 3),
        })

    # Simpan model terbaik dan hasil XAI agar aplikasi WebGIS langsung memuat cepat
    model_path = config.PROCESSED_DIR / "best_uhi_model.pkl"
    with open(model_path, "wb") as f:
        pickle.dump({"model_name": best_name, "model": best_model, "features": FEATURE_COLS}, f)

    xai_report = {
        "best_model": best_name,
        "cv_metrics": cv_summary,
        "shap_importance": shap_ranking,
        "train_r2": round(float(r2_score(y, best_model.predict(X))), 4),
        "train_rmse_c": round(float(np.sqrt(mean_squared_error(y, best_model.predict(X)))), 4),
        "train_mae_c": round(float(mean_absolute_error(y, best_model.predict(X))), 4),
    }
    with open(config.PROCESSED_DIR / "xai_metrics.json", "w", encoding="utf-8") as f:
        json.dump(xai_report, f, indent=2, ensure_ascii=False)

    return {
        "report": xai_report,
        "best_model": best_model,
        "X_sample": X_sample,
        "shap_values": shap_values,
    }


def simulate_bgi_mitigation(
    df: pd.DataFrame,
    model: Any,
    greening_pct: float = 20.0,
    cool_roof_pct: float = 15.0,
    water_buffer_reduction_pct: float = 15.0,
) -> dict[str, Any]:
    """
    Saya mensimulasikan skenario intervensi Blue-Green Infrastructure (BGI) pada
    seluruh piksel kawasan terbangun dan lahan terbuka di Depok. Fungsi ini memodifikasi
    fitur fisik (meningkatkan NDVI, menurunkan NDBI/intensitas urban, memperpendek jarak
    ke ruang hijau/biru) lalu memprediksi penurunan suhu (delta LST) memakai model ML terlatih.
    """
    X_base = df[FEATURE_COLS].copy()
    pred_base = model.predict(X_base)

    X_sim = X_base.copy()
    # Target intervensi difokuskan pada kawasan terbangun & lahan terbuka (LandCover >= 2)
    target_mask = df["LandCover"].isin([2, 3]).values

    g_factor = greening_pct / 100.0
    c_factor = cool_roof_pct / 100.0
    w_factor = water_buffer_reduction_pct / 100.0

    # Peningkatan kanopi vegetasi meningkatkan NDVI dan mengurangi jarak ke ruang hijau
    X_sim.loc[target_mask, "NDVI"] = np.clip(
        X_sim.loc[target_mask, "NDVI"] + g_factor * (0.65 - X_sim.loc[target_mask, "NDVI"]).clip(lower=0),
        -1.0,
        0.9,
    )
    X_sim.loc[target_mask, "Dist_Green_m"] = X_sim.loc[target_mask, "Dist_Green_m"] * (1.0 - 0.55 * g_factor)

    # Material atap dingin / reduksi permukaan kedap air menurunkan NDBI dan intensitas urban
    X_sim.loc[target_mask, "NDBI"] = np.clip(
        X_sim.loc[target_mask, "NDBI"] - c_factor * 0.22,
        -0.8,
        0.8,
    )
    X_sim.loc[target_mask, "Urban_Intensity"] = np.clip(
        X_sim.loc[target_mask, "Urban_Intensity"] * (1.0 - 0.35 * c_factor),
        0.0,
        100.0,
    )

    # Revitalisasi situ & koridor air memperpendek jarak ke infrastruktur biru
    X_sim.loc[target_mask, "Dist_Blue_m"] = X_sim.loc[target_mask, "Dist_Blue_m"] * (1.0 - 0.50 * w_factor)
    X_sim.loc[target_mask, "NDWI"] = np.clip(X_sim.loc[target_mask, "NDWI"] + 0.08 * w_factor, -1.0, 1.0)

    pred_sim = model.predict(X_sim)
    delta_c = pred_sim - pred_base

    hotspot_thresh_c = 44.0
    target_deltas = delta_c[target_mask]
    return {
        "pred_base_c": pred_base,
        "pred_sim_c": pred_sim,
        "delta_c": delta_c,
        "hotspot_threshold_c": hotspot_thresh_c,
        "mean_cooling_all_c": round(float(np.mean(delta_c)), 3),
        "mean_cooling_urban_c": round(float(np.mean(target_deltas)), 3),
        "max_cooling_urban_c": round(float(np.min(target_deltas)), 3),
        "hotspots_extreme_before": int(np.sum(pred_base >= hotspot_thresh_c)),
        "hotspots_extreme_after": int(np.sum(pred_sim >= hotspot_thresh_c)),
    }
