"""
Nama          : Daffa Hardhan
NPM           : 2306161763
Program Studi : Teknik Komputer, Departemen Teknik Elektro, FTUI
Mata Kuliah   : Teknologi Geospasial — Tugas Pengganti UAS (TPUAS)
Modul         : Pemuat Artefak & Model Ter-Cache (ui/data_loader.py)

Modul ini saya rancang khusus untuk memuat seluruh keluaran riil pipeline
(GeoTIFF, CSV, GeoJSON bangunan 3D, ringkasan JSON, dan model Random Forest)
dengan mekanisme cache Streamlit agar interaksi pengguna selalu responsif.
"""

from __future__ import annotations

import json
import pickle
from typing import Any

import pandas as pd
import rasterio
import streamlit as st

import config
from src.satellite_pipeline import build_reference_grid

RASTER_KEYS = (
    "lst_c",
    "suhii",
    "ndvi",
    "ndbi",
    "ndwi",
    "land_cover",
    "dem_elev_m",
    "slope_deg",
    "aspect_deg",
    "hillshade",
)


@st.cache_data(show_spinner=False)
def load_all_artifacts() -> dict[str, Any]:
    """
    Saya memuat seluruh hasil komputasi riil dari folder data/processed secara
    ter-cache agar perpindahan antar tab, slider 3D, dan simulasi AI berjalan cepat.
    """
    summary_path = config.PROCESSED_DIR / "pipeline_summary.json"
    if not summary_path.exists():
        return {}

    with open(summary_path, encoding="utf-8") as f:
        summary = json.load(f)

    df = pd.read_csv(config.PROCESSED_DIR / "depok_geospatial_dataset.csv")

    rasters = {}
    for key in RASTER_KEYS:
        tif_path = config.PROCESSED_DIR / f"depok_{key}.tif"
        if tif_path.exists():
            with rasterio.open(tif_path) as src:
                rasters[key] = src.read(1)

    buildings_geojson = {"type": "FeatureCollection", "features": []}
    bldg_path = config.PROCESSED_DIR / "depok_buildings_3d.geojson"
    if bldg_path.exists():
        with open(bldg_path, encoding="utf-8") as f:
            buildings_geojson = json.load(f)

    validation = {}
    val_path = config.PROCESSED_DIR / "scientific_validation.json"
    if val_path.exists():
        with open(val_path, encoding="utf-8") as f:
            validation = json.load(f)

    return {
        "summary": summary,
        "validation": validation,
        "df": df,
        "rasters": rasters,
        "buildings": buildings_geojson,
        "grid": build_reference_grid(),
    }


@st.cache_resource(show_spinner=False)
def load_trained_model() -> dict[str, Any]:
    """
    Saya memuat model Machine Learning terbaik (Random Forest / XGBoost) hasil
    pelatihan pipeline agar simulator mitigasi BGI dapat diprediksi secara real-time.
    """
    with open(config.PROCESSED_DIR / "best_uhi_model.pkl", "rb") as f:
        return pickle.load(f)
