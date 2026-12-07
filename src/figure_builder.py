"""
Nama          : Daffa Hardhan
NPM           : 2306161763
Program Studi : Teknik Komputer, Departemen Teknik Elektro, FTUI
Mata Kuliah   : Teknologi Geospasial — Tugas Pengganti UAS (TPUAS)
Modul         : Generator Grafik Publikasi Ilmiah 300 DPI (src/figure_builder.py)

Modul ini saya pisahkan dari skrip orkestrasi pipeline agar logika penyajian
visual statis (Matplotlib 300 DPI untuk makalah IEEE dan presentasi) berdiri
sendiri, mudah dimodifikasi gaya grafisnya, dan tidak mencampuri proses komputasi.
"""

from __future__ import annotations

from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import config


def _plot_multispectral_panel(landsat: dict[str, Any]) -> None:
    """
    Saya menyusun Gambar 1 (panel 2x2) berisi peta suhu permukaan (LST),
    indeks vegetasi (NDVI), indeks lahan terbangun (NDBI), serta klasifikasi
    tutupan lahan 4 kelas wilayah Depok beresolusi 300 DPI.
    """
    fig, axes = plt.subplots(2, 2, figsize=(11, 9.5), dpi=300)
    plat_lbl = str(landsat["meta"].get("platform", "landsat-9")).replace("-", " ").title()

    im0 = axes[0, 0].imshow(landsat["lst_c"], cmap="inferno")
    axes[0, 0].set_title(f"(a) Suhu Permukaan Tanah / LST {plat_lbl} (°C)", fontsize=10, fontweight="bold")
    plt.colorbar(im0, ax=axes[0, 0], fraction=0.046, pad=0.04, label="°C")

    im1 = axes[0, 1].imshow(landsat["ndvi"], cmap="RdYlGn", vmin=-0.1, vmax=0.8)
    axes[0, 1].set_title("(b) Indeks Vegetasi / NDVI (Bab 10)", fontsize=10, fontweight="bold")
    plt.colorbar(im1, ax=axes[0, 1], fraction=0.046, pad=0.04, label="NDVI")

    im2 = axes[1, 0].imshow(landsat["ndbi"], cmap="coolwarm", vmin=-0.4, vmax=0.35)
    axes[1, 0].set_title("(c) Indeks Lahan Terbangun / NDBI (Bab 10)", fontsize=10, fontweight="bold")
    plt.colorbar(im2, ax=axes[1, 0], fraction=0.046, pad=0.04, label="NDBI")

    lc_cmap = matplotlib.colors.ListedColormap(["#2b83ba", "#1a9641", "#fdae61", "#d7191c"])
    im3 = axes[1, 1].imshow(landsat["land_cover"], cmap=lc_cmap, vmin=0, vmax=3)
    axes[1, 1].set_title("(d) Klasifikasi Tutupan Lahan 4 Kelas", fontsize=10, fontweight="bold")
    cbar3 = plt.colorbar(im3, ax=axes[1, 1], fraction=0.046, pad=0.04, ticks=[0.375, 1.125, 1.875, 2.625])
    cbar3.ax.set_yticklabels(["Air", "Vegetasi", "Terbuka", "Terbangun"], fontsize=8)

    for ax in axes.ravel():
        ax.set_xticks([])
        ax.set_yticks([])
    plt.suptitle(
        f"Pemetaan Multispektral & Termal Kota Depok ({landsat['meta']['acquisition_date']})",
        fontsize=12,
        fontweight="bold",
    )
    plt.tight_layout()
    plt.savefig(config.FIGURES_DIR / "fig01_multispectral_lst_depok.png", dpi=300)
    plt.close(fig)


def _plot_terrain_panel(terrain: dict[str, Any], viewshed: dict[str, Any], profile: dict[str, Any]) -> None:
    """
    Saya menyusun Gambar 2 (panel 2x2) untuk merangkum analisis medan Bab 13:
    Copernicus DEM 30 m, Hillshade (45°/315°), Viewshed 3D menara sensor IoT UI,
    dan transek profil elevasi yang ditumpuk langsung dengan profil suhu LST.
    """
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 9.0), dpi=300)

    im_d = axes[0, 0].imshow(terrain["dem"], cmap="terrain")
    axes[0, 0].set_title("(a) Copernicus DEM 30 m (Elevasi m dpl)", fontsize=10, fontweight="bold")
    plt.colorbar(im_d, ax=axes[0, 0], fraction=0.046, pad=0.04, label="Meter")

    axes[0, 1].imshow(terrain["hillshade"], cmap="gray")
    axes[0, 1].set_title("(b) Hillshade (Alt 45°, Azimuth 315°)", fontsize=10, fontweight="bold")

    axes[1, 0].imshow(terrain["hillshade"], cmap="gray", alpha=0.8)
    vs_overlay = np.ma.masked_where(viewshed["viewshed_mask"] == 0, viewshed["viewshed_mask"])
    axes[1, 0].imshow(vs_overlay, cmap=matplotlib.colors.ListedColormap(["#00c853"]), alpha=0.55)
    axes[1, 0].set_title(
        f"(c) Viewshed Menara Sensor IoT UI (Terlihat {viewshed['visibility_pct']}%)",
        fontsize=10,
        fontweight="bold",
    )

    for ax in (axes[0, 0], axes[0, 1], axes[1, 0]):
        ax.set_xticks([])
        ax.set_yticks([])

    ax_p = axes[1, 1]
    d_km = np.array(profile["distance_m"]) / 1000.0
    ax_p.fill_between(d_km, profile["elevation_m"], min(profile["elevation_m"]) - 2, color="#90caf9", alpha=0.55)
    ax_p.plot(d_km, profile["elevation_m"], color="#1565c0", linewidth=2, label="Elevasi DEM (m)")
    ax_p.set_xlabel("Jarak Transek UI → Margonda → Ciliwung (km)", fontsize=8.5)
    ax_p.set_ylabel("Elevasi (m dpl)", color="#1565c0", fontsize=8.5)
    ax_p.set_title("(d) Profil Elevasi vs Suhu Permukaan (LST)", fontsize=10, fontweight="bold")
    ax_p.grid(alpha=0.3)

    ax_t = ax_p.twinx()
    ax_t.plot(d_km, profile["lst_c"], color="#d32f2f", linewidth=1.8, linestyle="--", label="LST (°C)")
    ax_t.set_ylabel("LST (°C)", color="#d32f2f", fontsize=8.5)

    plt.suptitle("Analisis Medan Digital (DEM, Hillshade, Viewshed & Profil) Kota Depok", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(config.FIGURES_DIR / "fig02_terrain_viewshed_profile.png", dpi=300)
    plt.close(fig)


def _plot_bgi_cooling_panel(df: pd.DataFrame) -> None:
    """
    Saya membuat Gambar 3 berisi diagram kotak (boxplot) sebaran LST tiap kelas
    tutupan lahan serta kurva peluruhan efek pendinginan menjauhi ruang hijau.
    """
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), dpi=300)
    order = ["Badan Air (Blue)", "Vegetasi Rapat (Green)", "Lahan Terbuka / Campuran", "Kawasan Terbangun"]
    colors = ["#2b83ba", "#1a9641", "#fdae61", "#d7191c"]
    box_data = [df.loc[df["LandCover_Label"] == lbl, "LST_C"].values for lbl in order]

    bp = axes[0].boxplot(
        box_data,
        tick_labels=["Air\n(Blue)", "Vegetasi\n(Green)", "Terbuka /\nCampuran", "Terbangun\n(Urban)"],
        patch_artist=True,
        showfliers=False,
    )
    for patch, c in zip(bp["boxes"], colors):
        patch.set_facecolor(c)
        patch.set_alpha(0.8)
    axes[0].set_ylabel("Suhu Permukaan Tanah / LST (°C)", fontsize=9.5)
    axes[0].set_title("(a) Distribusi LST per Kelas Tutupan Lahan", fontsize=10, fontweight="bold")
    axes[0].grid(axis="y", alpha=0.3)

    bins = np.arange(0, 650, 60)
    df_tmp = df.copy()
    df_tmp["dist_bin"] = pd.cut(df_tmp["Dist_Green_m"], bins=bins)
    grp = df_tmp.groupby("dist_bin", observed=False)["LST_C"].agg(["mean", "std"]).dropna()
    x_mid = [interval.mid for interval in grp.index]
    axes[1].plot(x_mid, grp["mean"], marker="o", color="#2e7d32", linewidth=2.2, label="Rerata LST (°C)")
    axes[1].fill_between(x_mid, grp["mean"] - grp["std"], grp["mean"] + grp["std"], color="#a5d6a7", alpha=0.4, label="± 1 SD")
    axes[1].set_xlabel("Jarak Euclidean dari Vegetasi Rapat / Hutan Kota (m)", fontsize=9.5)
    axes[1].set_ylabel("Rerata LST (°C)", fontsize=9.5)
    axes[1].set_title("(b) Gradien Kenaikan Suhu Menjauhi Ruang Hijau", fontsize=10, fontweight="bold")
    axes[1].legend(fontsize=8.5)
    axes[1].grid(alpha=0.3)

    plt.tight_layout()
    plt.savefig(config.FIGURES_DIR / "fig03_bgi_cooling_analysis.png", dpi=300)
    plt.close(fig)


def _plot_xai_simulation_panel(
    df: pd.DataFrame,
    xai: dict[str, Any],
    sim_moderate: dict[str, Any],
    sim_ambitious: dict[str, Any],
) -> None:
    """
    Saya membuat Gambar 4 berisi peringkat kontribusi fisik TreeSHAP pada model
    Machine Learning terbaik serta perbandingan rerata LST urban antar skenario BGI.
    """
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=300)
    shap_df = pd.DataFrame(xai["report"]["shap_importance"]).iloc[::-1]
    bar_colors = ["#d7191c" if "Memanaskan" in d else "#1a9641" for d in shap_df["direction"]]
    axes[0].barh(shap_df["label"], shap_df["mean_abs_shap_c"], color=bar_colors, alpha=0.85)
    axes[0].set_xlabel("Rata-rata |SHAP| terhadap LST (°C)", fontsize=9.5)
    axes[0].set_title(f"(a) Kontribusi Faktor Pemicu LST ({xai['report']['best_model']})", fontsize=10, fontweight="bold")
    axes[0].tick_params(axis="y", labelsize=8)
    axes[0].grid(axis="x", alpha=0.3)

    scenarios = ["Baseline\n(Aktual)", "Skenario BGI\nModerat (+15%)", "Skenario BGI\nAmbisius (+30%)"]
    urban_mask = df["LandCover"].isin([2, 3]).values
    means = [
        float(np.mean(sim_moderate["pred_base_c"][urban_mask])),
        float(np.mean(sim_moderate["pred_sim_c"][urban_mask])),
        float(np.mean(sim_ambitious["pred_sim_c"][urban_mask])),
    ]
    bars = axes[1].bar(scenarios, means, color=["#d7191c", "#fdae61", "#2b83ba"], width=0.52)
    axes[1].set_ylim(min(means) - 1.5, max(means) + 1.0)
    axes[1].set_ylabel("Rerata LST Kawasan Terbangun (°C)", fontsize=9.5)
    axes[1].set_title("(b) Simulasi Penurunan Suhu Intervensi BGI", fontsize=10, fontweight="bold")
    for b, val in zip(bars, means):
        axes[1].text(b.get_x() + b.get_width() / 2, val + 0.08, f"{val:.2f} °C", ha="center", va="bottom", fontweight="bold", fontsize=9)
    axes[1].grid(axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig(config.FIGURES_DIR / "fig04_xai_shap_and_simulation.png", dpi=300)
    plt.close(fig)


def generate_all_publication_figures(
    landsat: dict[str, Any],
    terrain: dict[str, Any],
    viewshed: dict[str, Any],
    profile: dict[str, Any],
    df: pd.DataFrame,
    xai: dict[str, Any],
    sim_moderate: dict[str, Any],
    sim_ambitious: dict[str, Any],
) -> None:
    """
    Saya memanggil keempat fungsi pembangkit grafik secara terurut untuk menghasilkan
    seluruh gambar publikasi 300 DPI di folder data/figures/.
    """
    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": "#444444"})
    _plot_multispectral_panel(landsat)
    _plot_terrain_panel(terrain, viewshed, profile)
    _plot_bgi_cooling_panel(df)
    _plot_xai_simulation_panel(df, xai, sim_moderate, sim_ambitious)
    print("[Figures] Seluruh 4 grafik publikasi (300 DPI) berhasil disimpan di data/figures/")
