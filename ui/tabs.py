"""
Nama          : Daffa Hardhan
NPM           : 2306161763
Program Studi : Teknik Komputer, Departemen Teknik Elektro, FTUI
Mata Kuliah   : Teknologi Geospasial — Tugas Pengganti UAS (TPUAS)
Modul         : Komponen Sidebar, KPI & Lima Tab Interaktif (ui/tabs.py)

Modul ini saya susun sebagai kumpulan komponen antarmuka modular tanpa emoji
untuk setiap cakupan bab pasca-UTS (Bab 9 hingga Bab 15) lengkap dengan kotak
legenda warna, label jenis sensor, dan ringkasan statistik dinamis per layer.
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

PLOTLY_TEMPLATE = "plotly_white"

# Skala warna diskrit 4 kelas tutupan lahan (0: Air, 1: Vegetasi, 2: Terbuka, 3: Terbangun)
LAND_COVER_COLORSCALE = [
    [0.00, "#0284C7"],
    [0.25, "#0284C7"],
    [0.25, "#15803D"],
    [0.50, "#15803D"],
    [0.50, "#EAB308"],
    [0.75, "#EAB308"],
    [0.75, "#DC2626"],
    [1.00, "#DC2626"],
]


def _platform_label(summary: dict[str, Any]) -> str:
    """
    Saya memformat nama satelit Landsat dari metadata STAC (mis. 'landsat-9')
    menjadi label judul yang konsisten di seluruh antarmuka WebGIS.
    """
    return str(summary["landsat"].get("platform", "landsat-9")).replace("-", " ").title()


def _fmt_int_id(value: int) -> str:
    """
    Saya memformat bilangan bulat menggunakan pemisah ribuan titik sesuai kaidah
    penulisan ilmiah bahasa Indonesia (mis. 5809 menjadi '5.809').
    """
    return f"{int(value):,}".replace(",", ".")


def _render_section_header(kicker: str, title: str) -> None:
    """
    Saya merender tajuk bagian bergaya editorial (kicker + judul tegas) di awal
    setiap tab agar hierarki informasi mudah dipindai secara visual.
    """
    st.markdown(
        f'<div class="section-kicker">{kicker}</div>'
        f'<div class="section-heading">{title}</div>',
        unsafe_allow_html=True,
    )


def _render_color_legend(
    title: str,
    sensor_badge: str,
    items: list[tuple[str, str]],
    note: str = "",
    is_thermal: bool = False,
) -> None:
    """
    Saya merender kotak legenda warna terstruktur lengkap dengan penanda jenis
    sensor (optik/termal/radar) dan keterangan arti tiap warna agar pengguna tidak
    bingung membaca peta maupun citra satelit.
    """
    badge_cls = "sensor-tag sensor-tag-thermal" if is_thermal else "sensor-tag"
    swatches_html = "".join(
        f'<span class="legend-item">'
        f'<span class="legend-swatch" style="background:{hex_col};"></span>'
        f'{label}</span>'
        for hex_col, label in items
    )
    note_html = f'<div class="legend-note">{note}</div>' if note else ""
    st.markdown(
        '<div class="legend-box">'
        '<div class="legend-header">'
        f'<span class="legend-title">{title}</span>'
        f'<span class="{badge_cls}">{sensor_badge}</span>'
        '</div>'
        f'<div class="legend-items">{swatches_html}</div>'
        f'{note_html}'
        '</div>',
        unsafe_allow_html=True,
    )


def _render_stat_strip(stats: list[tuple[str, str]]) -> None:
    """
    Saya merender pita metrik ringkas dinamis (Min, Rata-rata, Maks atau proporsi)
    yang langsung diperbarui setiap kali pengguna mengganti layer aktif.
    """
    cols_css = f"repeat({len(stats)}, minmax(0, 1fr))"
    cells_html = "".join(
        f'<div><div class="stat-cell-k">{k}</div><div class="stat-cell-v">{v}</div></div>'
        for k, v in stats
    )
    st.markdown(
        f'<div class="stat-strip" style="grid-template-columns:{cols_css};">{cells_html}</div>',
        unsafe_allow_html=True,
    )


def render_sidebar(summary: dict[str, Any], validation: dict[str, Any]) -> None:
    """
    Saya menampilkan panel samping bertema slate-navy berisi identitas penulis,
    provenans dataset satelit/DEM/OSM riil, dan ringkasan validasi lintas sensor.
    """
    plat_lbl = _platform_label(summary)
    aoi_cc = summary["landsat"].get("aoi_cloud_cover_pct", 0.0)
    harm = validation.get("cross_sensor_harmonization", {})
    r_harm = harm.get("s2_vs_l9_ndvi_pearson_r")

    with st.sidebar:
        st.markdown(
            '<div class="sidebar-brand">'
            '<p class="sidebar-brand-title">Depok Thermal-3D</p>'
            '<p class="sidebar-brand-sub">Cloud WebGIS 3D &amp; Explainable ML untuk Evaluasi SUHI dan Blue-Green Infrastructure</p>'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            '<div class="sidebar-card">'
            '<div class="sidebar-card-label">Identitas Peneliti</div>'
            '<div class="sidebar-kv"><span class="sidebar-k">Nama</span><span class="sidebar-v">Daffa Hardhan</span></div>'
            '<div class="sidebar-kv"><span class="sidebar-k">NPM</span><span class="sidebar-v">2306161763</span></div>'
            '<div class="sidebar-kv"><span class="sidebar-k">Program Studi</span><span class="sidebar-v">Teknik Komputer, FTUI</span></div>'
            '<div class="sidebar-kv"><span class="sidebar-k">Mata Kuliah</span><span class="sidebar-v">Teknologi Geospasial</span></div>'
            '</div>',
            unsafe_allow_html=True,
        )

        harm_row = (
            f'<div class="sidebar-kv"><span class="sidebar-k">Korelasi S2-L9</span>'
            f'<span class="sidebar-v">r = {r_harm:.4f}</span></div>'
            if r_harm is not None
            else ""
        )
        st.markdown(
            '<div class="sidebar-card">'
            '<div class="sidebar-card-label">Provenans Data Riil</div>'
            f'<div class="sidebar-kv"><span class="sidebar-k">{plat_lbl} (30 m)</span><span class="sidebar-v">{summary["landsat"]["acquisition_date"]}</span></div>'
            f'<div class="sidebar-kv"><span class="sidebar-k">Awan AOI (QA_PIXEL)</span><span class="sidebar-v">{aoi_cc:.2f}%</span></div>'
            f'<div class="sidebar-kv"><span class="sidebar-k">Sentinel-2C (10 m)</span><span class="sidebar-v">{summary["sentinel2"]["acquisition_date"]}</span></div>'
            f'{harm_row}'
            '<div class="sidebar-kv"><span class="sidebar-k">Elevasi DEM</span><span class="sidebar-v">Copernicus GLO-30</span></div>'
            f'<div class="sidebar-kv"><span class="sidebar-k">Bangunan 3D OSM</span><span class="sidebar-v">{_fmt_int_id(summary["osm_buildings_count"])} poligon</span></div>'
            f'<div class="sidebar-kv"><span class="sidebar-k">Grid Analisis</span><span class="sidebar-v">{_fmt_int_id(summary["valid_pixels"])} piksel</span></div>'
            '</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            '<div class="sidebar-card">'
            '<div class="sidebar-card-label">Identitas Scene Utama</div>'
            f'<div style="font-family: monospace; font-size: 0.72rem; word-break: break-all; color: #CBD5E1;">'
            f'{summary["landsat"]["scene_id"]}<br/><br/>{summary["sentinel2"]["scene_id"]}'
            '</div></div>',
            unsafe_allow_html=True,
        )


def render_kpi_header(summary: dict[str, Any]) -> None:
    """
    Saya merender tajuk utama dan lima kartu KPI metrik riil di bagian atas halaman
    sebagai ringkasan kuantitatif kondisi termal dan kinerja model.
    """
    plat_lbl = _platform_label(summary)
    bldg_str = _fmt_int_id(summary["osm_buildings_count"])
    px_str = _fmt_int_id(summary["valid_pixels"])
    best_row = max(summary["xai"]["cv_metrics"], key=lambda m: m["CV_R2"])

    lc_map = {row["LandCover_Label"]: row["lst_mean_c"] for row in summary["land_cover_stats"]}
    veg_delta = lc_map.get("Vegetasi Rapat (Green)", 39.07) - lc_map.get("Kawasan Terbangun", 44.51)

    st.markdown(
        '<div class="hero-header">'
        '<div class="hero-eyebrow">Tugas Pengganti UAS &middot; Teknologi Geospasial FTUI</div>'
        '<h1 class="hero-title">Depok Thermal-3D Cloud WebGIS</h1>'
        '<p class="hero-desc">Evaluasi <em>Surface Urban Heat Island</em> (SUHI), pemodelan medan digital 3D, '
        'dan simulasi pendinginan <em>Blue-Green Infrastructure</em> pada Koridor Margonda Raya, Kecamatan Beji, '
        'dan Kampus Universitas Indonesia.</p>'
        '<div class="hero-badges">'
        f'<span class="hero-badge">{plat_lbl} + Sentinel-2C 10 m</span>'
        '<span class="hero-badge">UTM 48S (EPSG:32748)</span>'
        '<span class="hero-badge">Copernicus DEM GLO-30</span>'
        f'<span class="hero-badge">{bldg_str} Bangunan 3D OSM</span>'
        '<span class="hero-badge">Cakupan Penuh Bab 9-15</span>'
        '</div></div>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<div class="kpi-grid">'
        '<div class="kpi-card">'
        '<div class="kpi-label">LST Rata-rata AOI</div>'
        f'<div class="kpi-value">{summary["landsat"]["lst_mean_c"]:.2f} °C</div>'
        f'<span class="kpi-sub kpi-sub-neutral">{px_str} piksel (30 m)</span>'
        '</div>'
        '<div class="kpi-card">'
        '<div class="kpi-label">Puncak Hotspot</div>'
        f'<div class="kpi-value">{summary["landsat"]["lst_max_c"]:.2f} °C</div>'
        f'<span class="kpi-sub kpi-sub-hot">+{summary["landsat"]["suhii_max_c"]:.2f} °C vs BGI</span>'
        '</div>'
        '<div class="kpi-card">'
        '<div class="kpi-label">Referensi BGI (UI)</div>'
        f'<div class="kpi-value">{summary["landsat"]["bgi_reference_lst_c"]:.2f} °C</div>'
        f'<span class="kpi-sub kpi-sub-cool">{veg_delta:+.2f} °C vs urban</span>'
        '</div>'
        '<div class="kpi-card">'
        '<div class="kpi-label">Suhu Udara (10 WIB)</div>'
        f'<div class="kpi-value">{summary["meteorology"]["air_temp_overpass_c"]:.1f} °C</div>'
        f'<span class="kpi-sub kpi-sub-neutral">RH {summary["meteorology"]["rh_overpass_pct"]}% &middot; {int(summary["meteorology"]["solar_rad_overpass_wm2"])} W/m²</span>'
        '</div>'
        '<div class="kpi-card">'
        '<div class="kpi-label">Akurasi Model (CV R²)</div>'
        f'<div class="kpi-value">{best_row["CV_R2"]:.4f}</div>'
        f'<span class="kpi-sub kpi-sub-accent">{best_row["Model"]} &middot; RMSE {best_row["CV_RMSE_C"]:.2f} °C</span>'
        '</div>'
        '</div>',
        unsafe_allow_html=True,
    )


def render_tab_multispectral(summary: dict[str, Any], rasters: dict[str, np.ndarray]) -> None:
    """
    Saya merender Tab 1 (Bab 9-11): pembandingan komposit RGB Sentinel-2 10 m
    dan Landsat 9 30 m, layer indeks spektral (NDVI/NDBI/NDWI), klasifikasi 4 kelas
    berlegenda warna diskrit, statistik dinamis layer aktif, dan rekap global tutupan lahan.
    """
    plat_lbl = _platform_label(summary)
    _render_section_header(
        "Modul 01 / Bab 9, 10, dan 11",
        f"Inspeksi Citra Multi-Sensor (Sentinel-2C 10 m vs {plat_lbl} 30 m) & Indeks Spektral",
    )

    comp_meta = {
        "comp_sentinel2_10m_natural.png": (
            "Sensor Optik 10 m (Bukan Suhu)",
            [
                ("#14532D", "Hijau Gelap: Kanopi Hutan UI"),
                ("#94A3B8", "Abu-abu / Terang: Atap & jalan Margonda"),
                ("#0F172A", "Gelap / Biru Tua: Danau & situ"),
            ],
            "Warna alami (Red-Green-Blue) beresolusi 10 m untuk mengenali bentuk bangunan, jalan, dan taman secara detail.",
        ),
        "comp_sentinel2_10m_cir.png": (
            "Sensor Optik NIR 10 m (Bukan Suhu)",
            [
                ("#DC2626", "Merah Terang: Vegetasi rapat & sehat"),
                ("#64748B", "Abu-abu / Sian: Beton, aspal & gedung"),
                ("#0F172A", "Hitam / Biru Tua: Badan air"),
            ],
            "Komposit Color Infrared (NIR-Red-Green): daun sehat memantulkan inframerah dekat kuat sehingga menyala merah terang.",
        ),
        "comp_landsat_432_natural.png": (
            "Sensor Optik 30 m (Bukan Suhu)",
            [
                ("#166534", "Hijau: Area vegetasi"),
                ("#CBD5E1", "Abu-abu / Terang: Kawasan terbangun"),
                ("#1E293B", "Gelap: Badan air"),
            ],
            "Warna alami Landsat 9 (Band 4-3-2, 30 m) sebagai pembanding langsung ketajaman spasial melawan Sentinel-2C 10 m.",
        ),
        "comp_landsat_543_cir.png": (
            "Sensor Optik NIR 30 m (Bukan Suhu)",
            [
                ("#DC2626", "Merah: Vegetasi rapat"),
                ("#94A3B8", "Abu-abu / Biru Muda: Permukaan kedap air"),
                ("#0F172A", "Hitam: Badan air"),
            ],
            "Komposit Color Infrared Landsat 9 (Band 5-4-3) untuk memisahkan batas hutan kota UI dari permukiman padat.",
        ),
        "comp_landsat_753_urban.png": (
            "Sensor Optik SWIR 30 m (Bukan Suhu)",
            [
                ("#9333EA", "Ungu / Magenta: Beton, aspal & atap urban"),
                ("#16A34A", "Hijau Terang: Vegetasi"),
                ("#0F172A", "Biru Tua / Hitam: Badan air"),
            ],
            "Komposit False Color Urban (Band 7-5-3) memanfaatkan kanal SWIR untuk menonjolkan kepadatan material terbangun.",
        ),
    }

    idx_meta = {
        "ndvi": (
            "Indeks Optik (NIR & Red)",
            [
                ("#B91C1C", "Merah (< 0,20): Beton / minim pohon"),
                ("#FACC15", "Kuning (0,20 - 0,45): Campuran / semak"),
                ("#15803D", "Hijau Tua (>= 0,45): Vegetasi rapat (Hutan UI)"),
            ],
            "Mengukur kerapatan vegetasi hijau (rentang -1 hingga +1). Semakin tinggi NDVI, efek naungan dan pendinginan makin kuat.",
        ),
        "ndbi": (
            "Indeks Optik (SWIR & NIR)",
            [
                ("#1D4ED8", "Biru (< -0,10): Vegetasi / badan air"),
                ("#F8FAFC", "Putih (~0,00): Zona transisi"),
                ("#B91C1C", "Merah Tua (> 0,05): Kawasan terbangun padat"),
            ],
            "Mengukur kepadatan permukaan kedap air (beton, aspal, atap). Variabel pemicu panas terkuat pada model TreeSHAP.",
        ),
        "ndwi": (
            "Indeks Optik (Green & NIR)",
            [
                ("#EFF6FF", "Biru Sangat Pucat (< -0,20): Daratan / bangunan"),
                ("#60A5FA", "Biru Sedang (-0,10 - 0,00): Lahan lembap"),
                ("#1E3A8A", "Biru Pekat (> 0,00): Badan air / Danau UI"),
            ],
            "Mendeteksi permukaan air terbuka (danau, situ, dan koridor sungai) yang berperan sebagai zona pendingin alami.",
        ),
        "land_cover": (
            "Klasifikasi 4 Kelas (Optik 30 m)",
            [
                ("#0284C7", "0: Badan Air (Blue)"),
                ("#15803D", "1: Vegetasi Rapat (Green)"),
                ("#EAB308", "2: Lahan Terbuka / Campuran"),
                ("#DC2626", "3: Kawasan Terbangun"),
            ],
            "Pengelompokan otomatis 28.199 piksel berdasarkan ambang NDVI, NDBI, dan MNDWI. Kelas ini menjadi dasar tabel statistik di bawah.",
        ),
    }

    c_left, c_right = st.columns([1.05, 1.0])
    with c_left:
        comp_choice = st.selectbox(
            "Komposit Kanal Citra Satelit:",
            [
                ("Sentinel-2C Natural Color (10 m)", "comp_sentinel2_10m_natural.png"),
                ("Sentinel-2C Color Infrared / Vegetasi (10 m)", "comp_sentinel2_10m_cir.png"),
                (f"{plat_lbl} Natural Color 4-3-2 (30 m)", "comp_landsat_432_natural.png"),
                (f"{plat_lbl} Color Infrared 5-4-3 (30 m)", "comp_landsat_543_cir.png"),
                (f"{plat_lbl} False Color Urban 7-5-3 (30 m)", "comp_landsat_753_urban.png"),
            ],
            format_func=lambda x: x[0],
        )
        img_path = config.PROCESSED_DIR / comp_choice[1]
        st.image(Image.open(img_path), caption=f"{comp_choice[0]} — Koridor UI, Beji, dan Margonda, Kota Depok", width="stretch")
        sensor_l, items_l, note_l = comp_meta[comp_choice[1]]
        _render_color_legend("Panduan Warna Komposit", sensor_l, items_l, note=note_l)

    with c_right:
        idx_choice = st.selectbox(
            "Layer Indeks Spektral & Klasifikasi:",
            [
                ("NDVI (Indeks Vegetasi)", "ndvi", "RdYlGn"),
                ("NDBI (Indeks Kawasan Terbangun)", "ndbi", "RdBu_r"),
                ("NDWI (Indeks Badan Air)", "ndwi", "Blues"),
                ("Klasifikasi Tutupan Lahan (4 Kelas)", "land_cover", "discrete"),
            ],
            format_func=lambda x: x[0],
        )
        arr = rasters[idx_choice[1]]
        if idx_choice[1] == "land_cover":
            fig_idx = go.Figure(
                data=go.Heatmap(
                    z=arr,
                    colorscale=LAND_COVER_COLORSCALE,
                    zmin=-0.5,
                    zmax=3.5,
                    colorbar=dict(
                        title="Kelas",
                        tickmode="array",
                        tickvals=[0, 1, 2, 3],
                        ticktext=["0: Air", "1: Vegetasi", "2: Terbuka", "3: Terbangun"],
                    ),
                )
            )
            fig_idx.update_yaxes(autorange="reversed", showticklabels=False)
            fig_idx.update_xaxes(showticklabels=False)
            fig_idx.update_layout(
                template=PLOTLY_TEMPLATE,
                title="Peta Klasifikasi Tutupan Lahan 4 Kelas Kota Depok (30 m)",
                height=420,
                margin=dict(l=10, r=10, t=42, b=10),
            )
        else:
            fig_idx = px.imshow(
                arr,
                color_continuous_scale=idx_choice[2],
                title=f"Peta {idx_choice[0]} Kota Depok (30 m)",
            )
            fig_idx.update_xaxes(showticklabels=False).update_yaxes(showticklabels=False)
            fig_idx.update_layout(template=PLOTLY_TEMPLATE, height=420, margin=dict(l=10, r=10, t=42, b=10))
        st.plotly_chart(fig_idx, width="stretch")

        # Statistik dinamis mengikuti pilihan dropdown layer kanan
        valid_vals = arr[np.isfinite(arr)]
        if idx_choice[1] == "land_cover":
            total_n = max(len(valid_vals), 1)
            pct_urban = float(np.sum(valid_vals == 3)) / total_n * 100.0
            pct_veg = float(np.sum(valid_vals == 1)) / total_n * 100.0
            pct_open = float(np.sum(valid_vals == 2)) / total_n * 100.0
            pct_water = float(np.sum(valid_vals == 0)) / total_n * 100.0
            _render_stat_strip([
                ("Terbangun", f"{pct_urban:.1f}%"),
                ("Terbuka / Campuran", f"{pct_open:.1f}%"),
                ("Vegetasi Rapat", f"{pct_veg:.1f}%"),
                ("Badan Air", f"{pct_water:.1f}%"),
            ])
        else:
            _render_stat_strip([
                ("Minimum Layer", f"{float(np.min(valid_vals)):.3f}"),
                ("Rata-rata Layer", f"{float(np.mean(valid_vals)):.3f}"),
                ("Maksimum Layer", f"{float(np.max(valid_vals)):.3f}"),
            ])

        sensor_r, items_r, note_r = idx_meta[idx_choice[1]]
        _render_color_legend("Panduan Warna Layer Aktif", sensor_r, items_r, note=note_r)

    st.markdown("##### Ringkasan Statistik Global per Kelas Tutupan Lahan (Tetap untuk Seluruh Depok)")
    st.caption(
        "Tabel ini merangkum seluruh 28.199 piksel Depok berdasarkan 4 kelas hasil Klasifikasi Tutupan Lahan "
        "dan menghubungkannya dengan suhu permukaan LST dari sensor termal Landsat 9 Band 10 (nilainya tetap "
        "sebagai rujukan global walaupun layer visualisasi di atas diganti)."
    )
    lc_df = pd.DataFrame(summary["land_cover_stats"]).rename(
        columns={
            "LandCover_Label": "Kelas Tutupan Lahan",
            "pixel_count": "Jumlah Piksel",
            "lst_mean_c": "Rerata LST (°C)",
            "lst_std_c": "Simpangan Baku (°C)",
            "lst_max_c": "Maksimum LST (°C)",
            "ndvi_mean": "Rerata NDVI",
            "ndbi_mean": "Rerata NDBI",
        }
    )
    for col, digits in [
        ("Rerata LST (°C)", 2),
        ("Simpangan Baku (°C)", 2),
        ("Maksimum LST (°C)", 2),
        ("Rerata NDVI", 3),
        ("Rerata NDBI", 3),
    ]:
        if col in lc_df.columns:
            lc_df[col] = lc_df[col].round(digits)
    st.dataframe(lc_df, width="stretch", hide_index=True)


def render_tab_climate_bgi(
    summary: dict[str, Any],
    validation: dict[str, Any],
    df: pd.DataFrame,
    rasters: dict[str, np.ndarray],
) -> None:
    """
    Saya merender Tab 2 (Bab 12): peta suhu permukaan (LST), distribusi boxplot
    pendinginan Blue-Green Infrastructure, validasi Open-Meteo, dan stabilitas 3 tanggal.
    """
    plat_lbl = _platform_label(summary)
    _render_section_header(
        "Modul 02 / Bab 12",
        "Pemetaan Suhu Permukaan (LST), Validasi Meteorologi & Pendinginan BGI",
    )

    col_a, col_b = st.columns(2)
    with col_a:
        fig_lst = px.imshow(
            rasters["lst_c"],
            color_continuous_scale="Inferno",
            title=f"Suhu Permukaan Tanah / LST {plat_lbl} Band 10 (°C)",
        )
        fig_lst.update_xaxes(showticklabels=False).update_yaxes(showticklabels=False)
        fig_lst.update_layout(template=PLOTLY_TEMPLATE, height=405, margin=dict(l=10, r=10, t=42, b=10))
        st.plotly_chart(fig_lst, width="stretch")
        _render_color_legend(
            "Skala Suhu Permukaan (LST)",
            f"Sensor Termal {plat_lbl} Band 10",
            [
                ("#280B53", "Ungu Gelap (32 - 38 °C): Danau & Hutan UI"),
                ("#B63679", "Magenta (39 - 42 °C): Vegetasi / Campuran"),
                ("#FB8861", "Oranye (43 - 45 °C): Permukiman padat"),
                ("#FCFFA4", "Kuning Terang (46 - 50 °C): Hotspot ekstrem"),
            ],
            note="Satu-satunya layer yang diukur langsung dari sensor radiasi termal (lwir11) dalam satuan derajat Celcius.",
            is_thermal=True,
        )

    with col_b:
        fig_box = px.box(
            df,
            x="LandCover_Label",
            y="LST_C",
            color="LandCover_Label",
            points=False,
            title="Distribusi LST: Blue-Green Infrastructure vs Kawasan Terbangun",
            labels={"LandCover_Label": "Kelas Tutupan Lahan", "LST_C": "LST (°C)"},
        )
        fig_box.update_layout(template=PLOTLY_TEMPLATE, height=405, showlegend=False, margin=dict(l=10, r=10, t=42, b=10))
        st.plotly_chart(fig_box, width="stretch")
        _render_color_legend(
            "Interpretasi Pendinginan BGI",
            "Perbandingan 4 Kelas Lahan",
            [
                ("#0284C7", "Badan Air: -7,94 °C vs urban"),
                ("#15803D", "Vegetasi Rapat: -5,44 °C vs urban"),
                ("#DC2626", "Kawasan Terbangun: rerata 44,51 °C"),
            ],
            note="Garis tengah tiap kotak menunjukkan nilai median suhu; posisi kotak Badan Air dan Vegetasi jauh lebih rendah daripada Kawasan Terbangun.",
        )

    meteo = summary["meteorology"]
    hours = [t[-5:] for t in meteo["hourly_times"]]
    fig_met = go.Figure()
    fig_met.add_trace(
        go.Scatter(
            x=hours,
            y=meteo["hourly_temp_c"],
            mode="lines+markers",
            name="Suhu Udara 2 m (Open-Meteo)",
            line=dict(color="#0F4C81", width=2.4),
        )
    )
    fig_met.add_hline(
        y=summary["landsat"]["lst_mean_c"],
        line_dash="dash",
        line_color="#DC2626",
        annotation_text=f"Rerata LST Landsat ({summary['landsat']['lst_mean_c']} °C)",
    )
    fig_met.add_hline(
        y=summary["landsat"]["bgi_reference_lst_c"],
        line_dash="dot",
        line_color="#15803D",
        annotation_text=f"Rerata LST BGI UI ({summary['landsat']['bgi_reference_lst_c']} °C)",
    )
    fig_met.update_layout(
        template=PLOTLY_TEMPLATE,
        title=f"Validasi Konteks Meteorologi Depok pada {meteo['date']} (Lintasan Satelit 10:00 WIB)",
        xaxis_title="Jam (WIB)",
        yaxis_title="Suhu (°C)",
        height=310,
        margin=dict(l=10, r=10, t=42, b=10),
    )
    st.plotly_chart(fig_met, width="stretch")

    multi = validation.get("multi_temporal_3dates")
    if multi:
        st.markdown("##### Validasi Stabilitas Multi-Temporal (3 Tanggal Bebas Awan 0,00% AOI)")
        multi_df = pd.DataFrame(multi)[
            [
                "date",
                "platform",
                "air_temp_10wib_c",
                "rh_10wib_pct",
                "lst_mean_c",
                "lst_water_c",
                "lst_veg_c",
                "lst_urban_c",
                "cooling_water_vs_urban_c",
                "cooling_veg_vs_urban_c",
            ]
        ].rename(
            columns={
                "date": "Tanggal",
                "platform": "Satelit",
                "air_temp_10wib_c": "T Udara 10 WIB (°C)",
                "rh_10wib_pct": "RH (%)",
                "lst_mean_c": "Rerata LST (°C)",
                "lst_water_c": "LST Air (°C)",
                "lst_veg_c": "LST Vegetasi (°C)",
                "lst_urban_c": "LST Urban (°C)",
                "cooling_water_vs_urban_c": "Delta Air (°C)",
                "cooling_veg_vs_urban_c": "Delta Vegetasi (°C)",
            }
        )
        st.dataframe(multi_df, width="stretch", hide_index=True)


def render_tab_terrain(rasters: dict[str, np.ndarray], grid: dict[str, Any]) -> None:
    """
    Saya merender Tab 3 (Bab 13): peta Copernicus DEM, Hillshade, Slope, Aspect,
    kalkulator Viewshed 3D interaktif, serta transek profil elevasi vs suhu LST.
    """
    _render_section_header(
        "Modul 03 / Bab 13",
        "Analisis Medan Digital (Copernicus DEM 30 m): Hillshade, Slope, Profil & Viewshed",
    )

    terrain_legends = {
        "Elevasi (m)": (
            "Sensor Radar DEM 30 m",
            [
                ("#1D4ED8", "Biru / Hijau (42 - 60 m): Lembah Sungai Ciliwung"),
                ("#D97706", "Kuning / Cokelat (65 - 85 m): Dataran UI & Beji"),
                ("#F8FAFC", "Terang (90 - 107 m): Punggungan tinggi selatan"),
            ],
            "Ketinggian permukaan tanah di atas permukaan laut (m dpl) dari Copernicus DEM GLO-30.",
        ),
        "Hillshade (45°/315°)": (
            "Relief Pencahayaan DEM",
            [
                ("#1E293B", "Gelap: Lereng membelakangi matahari"),
                ("#94A3B8", "Abu-abu Sedang: Dataran rata"),
                ("#F8FAFC", "Terang: Lereng menghadap matahari (barat laut)"),
            ],
            "Simulasi bayangan matahari (altitude 45°, azimuth 315°) untuk mempertegas alur lembah Ciliwung.",
        ),
        "Kemiringan / Slope (°)": (
            "Turunan Gradien DEM",
            [
                ("#FEF9C3", "Kuning Pucat (0 - 3°): Datar / landai"),
                ("#F97316", "Oranye (4 - 10°): Lereng sedang"),
                ("#991B1B", "Merah Tua (> 12°): Tebing curam bantaran sungai"),
            ],
            "Sudut kemiringan tanah dalam derajat; nilai terbesar muncul pada tebing curam Lembah Ciliwung.",
        ),
        "Arah Hadap / Aspect (°)": (
            "Arah Kompas Lereng",
            [
                ("#DC2626", "0° / 360°: Menghadap Utara"),
                ("#16A34A", "90°: Menghadap Timur"),
                ("#0284C7", "180°: Menghadap Selatan"),
                ("#9333EA", "270°: Menghadap Barat"),
            ],
            "Arah kompas kemiringan permukaan tanah yang memengaruhi sudut penerimaan sinar matahari pagi/sore.",
        ),
    }

    c_t1, c_t2 = st.columns(2)
    with c_t1:
        t_layer = st.radio(
            "Layer Terrain DEM:",
            ["Elevasi (m)", "Hillshade (45°/315°)", "Kemiringan / Slope (°)", "Arah Hadap / Aspect (°)"],
            horizontal=True,
        )
        t_map = {
            "Elevasi (m)": ("dem_elev_m", "Earth"),
            "Hillshade (45°/315°)": ("hillshade", "gray"),
            "Kemiringan / Slope (°)": ("slope_deg", "YlOrRd"),
            "Arah Hadap / Aspect (°)": ("aspect_deg", "HSV"),
        }
        k_t, cmap_t = t_map[t_layer]
        fig_t = px.imshow(rasters[k_t], color_continuous_scale=cmap_t, title=f"Peta {t_layer} Kota Depok")
        fig_t.update_xaxes(showticklabels=False).update_yaxes(showticklabels=False)
        fig_t.update_layout(template=PLOTLY_TEMPLATE, height=385, margin=dict(l=10, r=10, t=42, b=10))
        st.plotly_chart(fig_t, width="stretch")
        t_badge, t_items, t_note = terrain_legends[t_layer]
        _render_color_legend("Panduan Warna Terrain", t_badge, t_items, note=t_note)

    with c_t2:
        st.markdown("##### Analisis Jarak Pandang 3D (Viewshed) Menara Sensor IoT")
        obs_name = st.selectbox("Lokasi Menara Pengamat:", list(config.LANDMARKS.keys()), index=5)
        v_c1, v_c2 = st.columns(2)
        tower_h = v_c1.slider("Tinggi Menara Sensor (m)", 5, 45, 15, 5)
        rad_m = v_c2.slider("Radius Pantau (m)", 800, 3000, 2000, 200)
        vs = compute_viewshed(
            rasters["dem_elev_m"],
            grid,
            config.LANDMARKS[obs_name],
            observer_height_m=float(tower_h),
            max_radius_m=float(rad_m),
            save_output=False,
        )
        st.caption(f"Elevasi Tanah: **{vs['observer_ground_elev_m']} m** | Area Terlihat: **{vs['visible_area_km2']} km² ({vs['visibility_pct']}%)**")

        fig_vs = go.Figure()
        fig_vs.add_trace(go.Heatmap(z=rasters["hillshade"], colorscale="Gray", showscale=False))
        vs_z = np.where(vs["viewshed_mask"] == 1, 1.0, np.nan)
        fig_vs.add_trace(go.Heatmap(z=vs_z, colorscale=[[0, "rgba(21,128,61,0.58)"], [1, "rgba(21,128,61,0.58)"]], showscale=False))
        fig_vs.update_yaxes(autorange="reversed", showticklabels=False).update_xaxes(showticklabels=False)
        fig_vs.update_layout(template=PLOTLY_TEMPLATE, title="Zona Hijau: Terlihat Langsung (Line-of-Sight)", height=300, margin=dict(l=10, r=10, t=38, b=10))
        st.plotly_chart(fig_vs, width="stretch")
        _render_color_legend(
            "Panduan Warna Viewshed",
            "Analisis Line-of-Sight 3D",
            [
                ("#15803D", "Hijau: Terlihat langsung dari menara sensor"),
                ("#64748B", "Abu-abu: Terhalang kontur topografi / di luar radius"),
            ],
            note="Memetakan area bebas halangan kontur tanah untuk penempatan sensor cuaca/IoT nirkabel.",
        )

    st.divider()
    st.markdown("##### Transek Profil Elevasi vs Suhu Permukaan (LST)")
    p_c1, p_c2 = st.columns(2)
    lm_keys = list(config.LANDMARKS.keys())
    start_lm = p_c1.selectbox("Titik Awal Transek:", lm_keys, index=0)
    end_lm = p_c2.selectbox("Titik Akhir Transek:", lm_keys, index=4)
    if start_lm == end_lm:
        st.info(
            "Titik awal dan titik akhir transek saat ini sama. Pilih dua lokasi yang berbeda "
            "untuk membandingkan profil elevasi dan perubahan suhu permukaan (LST)."
        )
    else:
        prof = compute_elevation_profile(
            rasters["dem_elev_m"],
            rasters["lst_c"],
            rasters["ndvi"],
            grid,
            config.LANDMARKS[start_lm],
            config.LANDMARKS[end_lm],
        )
        st.caption(
            f"Panjang Transek: **{prof['total_distance_km']} km** | "
            f"Tanjakan Maks: **+{prof['max_uphill_pct']}%** | "
            f"Turunan Maks: **{prof['max_downhill_pct']}%**"
        )

        fig_prof = go.Figure()
        fig_prof.add_trace(go.Scatter(x=prof["distance_m"], y=prof["elevation_m"], fill="tozeroy", name="Elevasi DEM (m)", line=dict(color="#0F4C81")))
        fig_prof.add_trace(go.Scatter(x=prof["distance_m"], y=prof["lst_c"], name="Suhu LST (°C)", yaxis="y2", line=dict(color="#DC2626", dash="dash")))
        fig_prof.update_layout(
            template=PLOTLY_TEMPLATE,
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
    layer bangunan 3D OpenStreetMap, peta WebGL 3D PyDeck, legenda warna 3D, dan tombol unduh KMZ.
    """
    _render_section_header(
        "Modul 04 / Bab 14",
        "Geovisualisasi 3D Interaktif: Peta Prisma UHI & Ekstrusi Bangunan 3D OSM",
    )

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
    st.pydeck_chart(deck, width="stretch", height=520)

    is_temp = metric_3d[1] in ("SUHII_C", "LST_C")
    _render_color_legend(
        f"Legenda 3D — {metric_3d[0]}",
        "WebGL 3D (PyDeck + OSM)" if not is_temp else "Termal 3D (Landsat 9 + OSM)",
        [
            ("#1E82E6", "Biru Rendah: Zona sejuk (Hutan & Danau UI)"),
            ("#4BE1A0", "Hijau-Toska: Suhu menengah / transisi"),
            ("#FAAF19", "Kuning-Oranye: Panas permukiman"),
            ("#E11E0F", "Merah Tinggi: Hotspot ekstrem Margonda & Beji"),
            ("#CBD5E1", "Abu-abu Poligon: 5.809 Bangunan 3D OSM"),
        ],
        note="Tinggi tiap kolom prisma merepresentasikan besarnya variabel terpilih (dipertegas oleh slider Vertical Exaggeration). Arahkan kursor ke kolom untuk membaca nilai detail.",
        is_thermal=is_temp,
    )

    kmz_path = config.EXPORT_DIR / "Depok_UHI_3D_Prism.kmz"
    if kmz_path.exists():
        with open(kmz_path, "rb") as f:
            st.download_button(
                label="Unduh Peta Prisma 3D UHI Depok (.KMZ untuk Google Earth Pro)",
                data=f.read(),
                file_name="Depok_UHI_3D_Prism.kmz",
                mime="application/vnd.google-earth.kmz",
                type="primary",
            )


def render_tab_xai_simulator(
    summary: dict[str, Any],
    validation: dict[str, Any],
    df: pd.DataFrame,
    buildings: dict[str, Any],
    model_bundle: dict[str, Any],
) -> None:
    """
    Saya merender Tab 5 (Bab 15): benchmark 5-Fold & Spatial Block CV, grafik
    TreeSHAP, dan simulator skenario mitigasi BGI secara real-time.
    """
    _render_section_header(
        "Modul 05 / Bab 15",
        "Explainable Machine Learning (TreeSHAP), Spatial CV & Simulator Mitigasi BGI",
    )

    x1, x2 = st.columns([1.05, 1.25])
    with x1:
        st.markdown("##### Benchmark Validasi Silang (Random 5-Fold CV)")
        cv_df = pd.DataFrame(summary["xai"]["cv_metrics"]).rename(
            columns={
                "Model": "Model",
                "CV_R2": "R²",
                "CV_RMSE_C": "RMSE (°C)",
                "CV_MAE_C": "MAE (°C)",
            }
        )
        st.dataframe(cv_df, width="stretch", hide_index=True)
        if validation.get("spatial_block_cv"):
            st.markdown("##### Uji Generalisasi Spasial (Spatial Block 4-Kuadran CV)")
            sp_df = pd.DataFrame(validation["spatial_block_cv"]).rename(
                columns={
                    "Model": "Model",
                    "Spatial_CV_R2": "R² Spasial",
                    "Spatial_CV_RMSE_C": "RMSE Spasial (°C)",
                    "Spatial_CV_MAE_C": "MAE Spasial (°C)",
                }
            )
            st.dataframe(sp_df, width="stretch", hide_index=True)

    with x2:
        shap_df = pd.DataFrame(summary["xai"]["shap_importance"]).sort_values("mean_abs_shap_c", ascending=True)
        fig_shap = px.bar(
            shap_df,
            x="mean_abs_shap_c",
            y="label",
            color="direction",
            orientation="h",
            color_discrete_map={"Memanaskan (+)": "#DC2626", "Mendinginkan (-)": "#15803D"},
            title="TreeSHAP Feature Attribution: Kontribusi Faktor Fisik terhadap LST (°C)",
            labels={"mean_abs_shap_c": "Rata-rata |SHAP| (°C)", "label": "Variabel Geospasial"},
        )
        fig_shap.update_layout(template=PLOTLY_TEMPLATE, height=370, margin=dict(l=10, r=10, t=42, b=10))
        st.plotly_chart(fig_shap, width="stretch")

    st.divider()
    st.markdown("##### Simulator Interaktif Skenario Mitigasi Blue-Green Infrastructure (What-If)")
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
    st.pydeck_chart(deck_sim, width="stretch", height=430)
    _render_color_legend(
        "Legenda Simulasi Pendinginan 3D",
        "Prediksi Random Forest (Delta LST)",
        [
            ("#1478DC", "Biru Datar (~0 °C): Zona sudah sejuk / perubahan kecil"),
            ("#14B4C8", "Biru-Toska Sedang (-1 s/d -2 °C): Penurunan suhu moderat"),
            ("#14F08C", "Hijau-Toska Tinggi (-3 s/d -5 °C): Efek pendinginan terkuat"),
        ],
        note="Semakin tinggi kolom toska pada peta 3D, semakin besar penurunan suhu (°C) yang diprediksi model jika intervensi BGI diterapkan pada lokasi tersebut.",
    )
