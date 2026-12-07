"""
Nama          : Daffa Hardhan
NPM           : 2306161763
Program Studi : Teknik Komputer, Departemen Teknik Elektro, FTUI
Mata Kuliah   : Teknologi Geospasial — Tugas Pengganti UAS (TPUAS)
Modul         : Komponen Sidebar, KPI & Lima Tab Interaktif (ui/tabs.py)

Modul ini saya susun sebagai kumpulan komponen antarmuka modular untuk setiap
cakupan bab pasca-UTS (Bab 9 hingga Bab 15) sehingga setiap tab ringkas,
terisolasi, dan mudah dikembangkan tanpa membengkakkan app.py.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from PIL import Image

import config
from src.terrain_engine import compute_elevation_profile, compute_viewshed
from src.xai_model import simulate_bgi_mitigation
from ui.map_3d import build_3d_deck


def _platform_label(summary: dict[str, Any]) -> str:
    """
    Saya memformat nama satelit Landsat dari metadata STAC (mis. 'landsat-9')
    menjadi label judul yang konsisten di seluruh antarmuka WebGIS.
    """
    return str(summary["landsat"].get("platform", "landsat-9")).replace("-", " ").title()


def render_sidebar(summary: dict[str, Any]) -> None:
    """
    Saya menampilkan panel samping berisi identitas mahasiswa dan seluruh metadata
    dataset riil (ID scene satelit, tanggal, tutupan awan AOI, DEM, dan jumlah bangunan).
    """
    plat_lbl = _platform_label(summary)
    aoi_cc = summary["landsat"].get("aoi_cloud_cover_pct", 0.0)

    with st.sidebar:
        st.markdown("## 🌍 Depok Thermal-3D")
        st.caption("WebGIS 3D & Explainable AI untuk Evaluasi UHI dan Blue-Green Infrastructure")
        st.divider()
        st.markdown(
            "**Mahasiswa:** Daffa Hardhan  \n"
            "**NPM:** `2306161763`  \n"
            "**Prodi:** Teknik Komputer, FTUI  \n"
            "**Mata Kuliah:** Teknologi Geospasial (TPUAS)"
        )
        st.divider()
        st.markdown("### 🛰️ Metadata Data Riil")
        st.info(
            f"**{plat_lbl} (30 m + Termal):**  \n`{summary['landsat']['scene_id']}`  \n"
            f"Tanggal: `{summary['landsat']['acquisition_date']}` (Awan AOI: {aoi_cc:.1f}%)  \n\n"
            f"**Sentinel-2 (10 m):**  \n`{summary['sentinel2']['scene_id'][:28]}...`  \n"
            f"Tanggal: `{summary['sentinel2']['acquisition_date']}` (Awan {summary['sentinel2']['cloud_cover_pct']}%)  \n\n"
            f"**DEM:** Copernicus GLO-30 (30 m)  \n"
            f"**Bangunan 3D OSM:** `{summary['osm_buildings_count']:,}` poligon  \n"
            f"**Piksel Valid AOI:** `{summary['valid_pixels']:,}` sel"
        )


def render_kpi_header(summary: dict[str, Any]) -> None:
    """
    Saya menampilkan judul aplikasi beserta lima metrik KPI utama hasil komputasi
    riil sebagai ringkasan eksekutif di bagian atas halaman WebGIS.
    """
    st.title("Depok Thermal-3D Cloud WebGIS")
    st.markdown(
        "Evaluasi *Surface Urban Heat Island* (SUHI), Topografi 3D, dan Efek Pendinginan *Blue-Green Infrastructure* "
        "pada Koridor Margonda Raya — Beji — Universitas Indonesia (**Cakupan Lengkap Bab 9–15**)."
    )

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("LST Rata-rata AOI", f"{summary['landsat']['lst_mean_c']:.2f} °C")
    k2.metric("Suhu Puncak Hotspot", f"{summary['landsat']['lst_max_c']:.2f} °C", f"+{summary['landsat']['suhii_max_c']:.2f} °C vs BGI")
    k3.metric("Suhu Referensi BGI (UI)", f"{summary['landsat']['bgi_reference_lst_c']:.2f} °C")
    k4.metric("Suhu Udara (Open-Meteo)", f"{summary['meteorology']['air_temp_overpass_c']} °C", f"RH {summary['meteorology']['rh_overpass_pct']}%")
    best_r2 = max(m["CV_R2"] for m in summary["xai"]["cv_metrics"])
    k5.metric("Akurasi Model XAI (CV R²)", f"{best_r2:.3f}", summary["xai"]["best_model"])


def render_tab_multispectral(summary: dict[str, Any], rasters: dict[str, np.ndarray]) -> None:
    """
    Saya merender Tab 1 (Bab 9–11): pembandingan komposit RGB Sentinel-2 10 m
    dan Landsat 30 m, layer indeks spektral (NDVI/NDBI/NDWI), dan statistik tutupan lahan.
    """
    plat_lbl = _platform_label(summary)
    st.subheader(f"Inspeksi Citra Multi-Sensor (Sentinel-2 10 m vs {plat_lbl} 30 m) & Indeks Spektral")

    c_left, c_right = st.columns([1.05, 1.0])
    with c_left:
        comp_choice = st.selectbox(
            "Pilih Komposit Kanal Citra Satelit (Bab 9 & Bab 11):",
            [
                ("Sentinel-2 Natural Color (10 m — Detail Tinggi)", "comp_sentinel2_10m_natural.png"),
                ("Sentinel-2 Color Infrared / Vegetasi (10 m)", "comp_sentinel2_10m_cir.png"),
                (f"{plat_lbl} Natural Color 4-3-2 (30 m)", "comp_landsat_432_natural.png"),
                (f"{plat_lbl} Color Infrared 5-4-3 (30 m)", "comp_landsat_543_cir.png"),
                (f"{plat_lbl} False Color Urban 7-5-3 (30 m)", "comp_landsat_753_urban.png"),
            ],
            format_func=lambda x: x[0],
        )
        img_path = config.PROCESSED_DIR / comp_choice[1]
        st.image(Image.open(img_path), caption=f"{comp_choice[0]} — Koridor UI, Beji & Margonda, Kota Depok", width="stretch")

    with c_right:
        idx_choice = st.selectbox(
            "Pilih Layer Indeks Spektral / Klasifikasi (Bab 10):",
            [
                ("NDVI (Vegetasi)", "ndvi", "RdYlGn"),
                ("NDBI (Terbangun)", "ndbi", "RdBu_r"),
                ("NDWI (Badan Air)", "ndwi", "Blues"),
                ("Klasifikasi Tutupan Lahan (4 Kelas)", "land_cover", "Turbo"),
            ],
            format_func=lambda x: x[0],
        )
        fig_idx = px.imshow(rasters[idx_choice[1]], color_continuous_scale=idx_choice[2], title=f"Peta {idx_choice[0]} Kota Depok (30 m)")
        fig_idx.update_xaxes(showticklabels=False).update_yaxes(showticklabels=False)
        fig_idx.update_layout(height=430, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig_idx, width="stretch")

    st.markdown("#### Ringkasan Statistik per Kelas Tutupan Lahan")
    st.dataframe(pd.DataFrame(summary["land_cover_stats"]), width="stretch", hide_index=True)


def render_tab_climate_bgi(summary: dict[str, Any], df: pd.DataFrame, rasters: dict[str, np.ndarray]) -> None:
    """
    Saya merender Tab 2 (Bab 12): peta suhu permukaan (LST), distribusi boxplot
    efek pendinginan Blue-Green Infrastructure, dan validasi suhu udara Open-Meteo.
    """
    plat_lbl = _platform_label(summary)
    st.subheader("Pemetaan Suhu Permukaan (LST), Validasi Meteorologi & Pendinginan Blue-Green Infrastructure")

    col_a, col_b = st.columns(2)
    with col_a:
        fig_lst = px.imshow(rasters["lst_c"], color_continuous_scale="Inferno", title=f"Suhu Permukaan Tanah / LST {plat_lbl} Band 10 (°C)")
        fig_lst.update_xaxes(showticklabels=False).update_yaxes(showticklabels=False)
        fig_lst.update_layout(height=420, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig_lst, width="stretch")

    with col_b:
        fig_box = px.box(
            df,
            x="LandCover_Label",
            y="LST_C",
            color="LandCover_Label",
            points=False,
            title="Perbandingan Distribusi LST: Blue-Green Infrastructure vs Kawasan Terbangun",
            labels={"LandCover_Label": "Kelas Tutupan Lahan", "LST_C": "LST (°C)"},
        )
        fig_box.update_layout(height=420, showlegend=False, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig_box, width="stretch")

    meteo = summary["meteorology"]
    hours = [t[-5:] for t in meteo["hourly_times"]]
    fig_met = go.Figure()
    fig_met.add_trace(go.Scatter(x=hours, y=meteo["hourly_temp_c"], mode="lines+markers", name="Suhu Udara 2 m (Open-Meteo)", line=dict(color="#1e88e5", width=2.5)))
    fig_met.add_hline(y=summary["landsat"]["lst_mean_c"], line_dash="dash", line_color="#e53935", annotation_text=f"Rerata LST Landsat ({summary['landsat']['lst_mean_c']} °C)")
    fig_met.add_hline(y=summary["landsat"]["bgi_reference_lst_c"], line_dash="dot", line_color="#2e7d32", annotation_text=f"Rerata LST BGI UI ({summary['landsat']['bgi_reference_lst_c']} °C)")
    fig_met.update_layout(title=f"Validasi Konteks Meteorologi Depok pada {meteo['date']} (Lintasan Landsat ~10:00 WIB)", xaxis_title="Jam (WIB)", yaxis_title="Suhu (°C)", height=320)
    st.plotly_chart(fig_met, width="stretch")


def render_tab_terrain(rasters: dict[str, np.ndarray], grid: dict[str, Any]) -> None:
    """
    Saya merender Tab 3 (Bab 13): peta Copernicus DEM, Hillshade, Slope, Aspect,
    kalkulator Viewshed 3D interaktif, serta transek profil elevasi vs suhu LST.
    """
    st.subheader("Analisis Medan Digital (Copernicus DEM 30 m): Hillshade, Slope, Profil Elevasi & Viewshed")

    c_t1, c_t2 = st.columns(2)
    with c_t1:
        t_layer = st.radio("Pilih Layer Terrain DEM:", ["Elevasi (m)", "Hillshade (45°/315°)", "Kemiringan / Slope (°)", "Arah Hadap / Aspect (°)"], horizontal=True)
        t_map = {
            "Elevasi (m)": ("dem_elev_m", "Earth"),
            "Hillshade (45°/315°)": ("hillshade", "gray"),
            "Kemiringan / Slope (°)": ("slope_deg", "YlOrRd"),
            "Arah Hadap / Aspect (°)": ("aspect_deg", "HSV"),
        }
        k_t, cmap_t = t_map[t_layer]
        fig_t = px.imshow(rasters[k_t], color_continuous_scale=cmap_t, title=f"Peta {t_layer} Kota Depok")
        fig_t.update_xaxes(showticklabels=False).update_yaxes(showticklabels=False)
        fig_t.update_layout(height=400, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig_t, width="stretch")

    with c_t2:
        st.markdown("#### Analisis Jarak Pandang 3D (Viewshed) Menara Sensor IoT")
        obs_name = st.selectbox("Lokasi Menara Pengamat:", list(config.LANDMARKS.keys()), index=5)
        v_c1, v_c2 = st.columns(2)
        tower_h = v_c1.slider("Tinggi Menara Sensor (m)", 5, 45, 15, 5)
        rad_m = v_c2.slider("Radius Pantau (m)", 800, 3000, 2000, 200)
        vs = compute_viewshed(rasters["dem_elev_m"], grid, config.LANDMARKS[obs_name], observer_height_m=float(tower_h), max_radius_m=float(rad_m))
        st.caption(f"Elevasi Tanah: **{vs['observer_ground_elev_m']} m** | Area Terlihat: **{vs['visible_area_km2']} km² ({vs['visibility_pct']}%)**")

        fig_vs = go.Figure()
        fig_vs.add_trace(go.Heatmap(z=rasters["hillshade"], colorscale="Gray", showscale=False))
        vs_z = np.where(vs["viewshed_mask"] == 1, 1.0, np.nan)
        fig_vs.add_trace(go.Heatmap(z=vs_z, colorscale=[[0, "rgba(0,200,83,0.6)"], [1, "rgba(0,200,83,0.6)"]], showscale=False))
        fig_vs.update_yaxes(autorange="reversed", showticklabels=False).update_xaxes(showticklabels=False)
        fig_vs.update_layout(title="Zona Hijau = Terlihat Langsung (Line-of-Sight)", height=315, margin=dict(l=10, r=10, t=35, b=10))
        st.plotly_chart(fig_vs, width="stretch")

    st.divider()
    st.markdown("#### Transek Profil Elevasi vs Suhu Permukaan (LST)")
    p_c1, p_c2 = st.columns(2)
    lm_keys = list(config.LANDMARKS.keys())
    start_lm = p_c1.selectbox("Titik Awal Transek:", lm_keys, index=0)
    end_lm = p_c2.selectbox("Titik Akhir Transek:", lm_keys, index=4)
    prof = compute_elevation_profile(rasters["dem_elev_m"], rasters["lst_c"], rasters["ndvi"], grid, config.LANDMARKS[start_lm], config.LANDMARKS[end_lm])
    st.caption(f"Panjang Transek: **{prof['total_distance_km']} km** | Tanjakan Maks: **+{prof['max_uphill_pct']}%** | Turunan Maks: **{prof['max_downhill_pct']}%**")

    fig_prof = go.Figure()
    fig_prof.add_trace(go.Scatter(x=prof["distance_m"], y=prof["elevation_m"], fill="tozeroy", name="Elevasi DEM (m)", line=dict(color="#1565c0")))
    fig_prof.add_trace(go.Scatter(x=prof["distance_m"], y=prof["lst_c"], name="Suhu LST (°C)", yaxis="y2", line=dict(color="#d32f2f", dash="dash")))
    fig_prof.update_layout(
        xaxis_title="Jarak Sepanjang Transek (m)",
        yaxis=dict(title="Elevasi (m dpl)"),
        yaxis2=dict(title="LST (°C)", overlaying="y", side="right"),
        height=300,
        margin=dict(l=10, r=10, t=20, b=10),
    )
    st.plotly_chart(fig_prof, width="stretch")


def render_tab_3d_webgis(df: pd.DataFrame, buildings: dict[str, Any]) -> None:
    """
    Saya merender Tab 4 (Bab 14): kontrol Vertical Exaggeration, Pitch kamera,
    layer bangunan 3D OpenStreetMap, peta WebGL 3D PyDeck, dan tombol unduh KMZ.
    """
    st.subheader("Geovisualisasi 3D Interaktif: Peta Prisma UHI + Ekstrusi Bangunan 3D OpenStreetMap")

    d1, d2, d3, d4 = st.columns([1.2, 1.0, 1.0, 1.0])
    metric_3d = d1.selectbox(
        "Variabel Ekstrusi 3D:",
        [("Intensitas UHI / SUHII (°C)", "SUHII_C"), ("Suhu Permukaan / LST (°C)", "LST_C"), ("Intensitas Urban (0-100)", "Urban_Intensity")],
        format_func=lambda x: x[0],
    )
    ve_val = d2.slider("Vertical Exaggeration (Bab 13-14)", 0.5, 3.5, 1.5, 0.25)
    pitch_val = d3.slider("Sudut Kemiringan Kamera (Pitch)", 15, 70, 52, 5)
    show_bldg = d4.checkbox("Tampilkan Bangunan 3D OSM", value=True)

    deck = build_3d_deck(df, buildings, metric_3d[1], exaggeration=ve_val, pitch=pitch_val, show_prism=True, show_buildings=show_bldg)
    st.pydeck_chart(deck, width="stretch", height=540)

    kmz_path = config.EXPORT_DIR / "Depok_UHI_3D_Prism.kmz"
    if kmz_path.exists():
        with open(kmz_path, "rb") as f:
            st.download_button(
                label="📥 Unduh Peta Prisma 3D UHI Depok (.KMZ untuk Google Earth Pro)",
                data=f.read(),
                file_name="Depok_UHI_3D_Prism.kmz",
                mime="application/vnd.google-earth.kmz",
            )


def render_tab_xai_simulator(
    summary: dict[str, Any],
    df: pd.DataFrame,
    buildings: dict[str, Any],
    model_bundle: dict[str, Any],
) -> None:
    """
    Saya merender Tab 5 (Bab 15): tabel benchmark 5-Fold CV, grafik kontribusi
    TreeSHAP, dan simulator skenario mitigasi Blue-Green Infrastructure secara real-time.
    """
    st.subheader("Explainable Machine Learning (TreeSHAP) & Simulator Skenario Mitigasi BGI")

    x1, x2 = st.columns([1.0, 1.3])
    with x1:
        st.markdown("#### Benchmark Validasi Silang 5-Fold")
        st.dataframe(pd.DataFrame(summary["xai"]["cv_metrics"]), width="stretch", hide_index=True)
        best_r2 = max(m["CV_R2"] for m in summary["xai"]["cv_metrics"])
        st.success(f"Model Terbaik: **{summary['xai']['best_model']}** (5-Fold CV R² = **{best_r2:.4f}**)")

    with x2:
        shap_df = pd.DataFrame(summary["xai"]["shap_importance"]).sort_values("mean_abs_shap_c", ascending=True)
        fig_shap = px.bar(
            shap_df,
            x="mean_abs_shap_c",
            y="label",
            color="direction",
            orientation="h",
            color_discrete_map={"Memanaskan (+)": "#d7191c", "Mendinginkan (-)": "#1a9641"},
            title="TreeSHAP Feature Attribution: Kontribusi Faktor Fisik terhadap LST (°C)",
            labels={"mean_abs_shap_c": "Rata-rata |SHAP| (°C)", "label": "Variabel Geospasial"},
        )
        fig_shap.update_layout(height=360, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig_shap, width="stretch")

    st.divider()
    st.markdown("#### 🧪 Simulator Interaktif Skenario Mitigasi *Blue-Green Infrastructure* (What-If)")
    s1, s2, s3 = st.columns(3)
    green_pct = s1.slider("Penambahan Ruang Hijau / Kanopi (+% NDVI)", 0, 50, 25, 5)
    cool_pct = s2.slider("Adopsi Atap Dingin / Reduksi Kedap Air (%)", 0, 50, 20, 5)
    water_pct = s3.slider("Revitalisasi Koridor Air / Situ (%)", 0, 50, 15, 5)

    sim = simulate_bgi_mitigation(
        df,
        model_bundle["model"],
        greening_pct=float(green_pct),
        cool_roof_pct=float(cool_pct),
        water_buffer_reduction_pct=float(water_pct),
    )
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Rerata Penurunan Suhu Urban", f"{sim['mean_cooling_urban_c']:+.2f} °C")
    m2.metric("Pendinginan Maksimal Lokal", f"{sim['max_cooling_urban_c']:+.2f} °C")
    m3.metric("Hotspot Ekstrem ≥ 44 °C (Sebelum)", f"{sim['hotspots_extreme_before']:,} sel")
    delta_hs = sim["hotspots_extreme_after"] - sim["hotspots_extreme_before"]
    m4.metric("Hotspot Ekstrem ≥ 44 °C (Sesudah)", f"{sim['hotspots_extreme_after']:,} sel", f"{delta_hs:,} sel", delta_color="inverse")

    df_sim = df.copy()
    df_sim["Delta_LST_C"] = sim["delta_c"]
    deck_sim = build_3d_deck(df_sim, buildings, "Delta_LST_C", exaggeration=1.8, pitch=50, show_prism=True, show_buildings=False, palette_mode="cooling")
    st.pydeck_chart(deck_sim, width="stretch", height=440)
