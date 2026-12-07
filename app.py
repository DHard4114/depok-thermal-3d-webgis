"""
Nama          : Daffa Hardhan
NPM           : 2306161763
Program Studi : Teknik Komputer, Departemen Teknik Elektro, FTUI
Mata Kuliah   : Teknologi Geospasial — Tugas Pengganti UAS (TPUAS)
Modul         : Entry Point Aplikasi Depok Thermal-3D Cloud WebGIS (app.py)

Berkas ini saya buat seramping mungkin sebagai entry point utama Streamlit yang
menghubungkan pemuat data ter-cache (ui/data_loader.py) dengan komponen sidebar,
KPI header, dan lima tab interaktif (ui/tabs.py) yang mencakup penuh Bab 9–15.
"""

from __future__ import annotations

import streamlit as st

from ui.data_loader import load_all_artifacts, load_trained_model
from ui.tabs import (
    render_kpi_header,
    render_sidebar,
    render_tab_3d_webgis,
    render_tab_climate_bgi,
    render_tab_multispectral,
    render_tab_terrain,
    render_tab_xai_simulator,
)

st.set_page_config(
    page_title="Depok Thermal-3D WebGIS | Daffa Hardhan (2306161763)",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)


def main() -> None:
    """
    Saya memuat seluruh artefak terverifikasi lalu menyusun alur halaman utama
    WebGIS 3D Depok ke dalam lima tab tematik pasca-UTS.
    """
    data = load_all_artifacts()
    if not data:
        st.error("Data hasil pipeline belum ditemukan. Jalankan terlebih dahulu: `python scripts/run_pipeline.py`")
        st.stop()

    summary = data["summary"]
    df = data["df"]
    rasters = data["rasters"]
    buildings = data["buildings"]
    grid = data["grid"]
    model_bundle = load_trained_model()

    render_sidebar(summary)
    render_kpi_header(summary)

    tabs = st.tabs([
        "1. Multispektral & Citra 10 m (Bab 9–11)",
        "2. Iklim, LST & Efek BGI (Bab 12)",
        "3. DEM, Profil & Viewshed (Bab 13)",
        "4. Geovisualisasi 3D & KMZ (Bab 14)",
        "5. Explainable AI & Simulator BGI (Bab 15)",
    ])

    with tabs[0]:
        render_tab_multispectral(summary, rasters)
    with tabs[1]:
        render_tab_climate_bgi(summary, df, rasters)
    with tabs[2]:
        render_tab_terrain(rasters, grid)
    with tabs[3]:
        render_tab_3d_webgis(df, buildings)
    with tabs[4]:
        render_tab_xai_simulator(summary, df, buildings, model_bundle)


if __name__ == "__main__":
    main()
