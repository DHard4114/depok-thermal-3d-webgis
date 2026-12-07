"""
Nama          : Daffa Hardhan
NPM           : 2306161763
Program Studi : Teknik Komputer, Departemen Teknik Elektro, FTUI
Mata Kuliah   : Teknologi Geospasial — Tugas Pengganti UAS (TPUAS)
Modul         : Builder Peta 3D WebGL PyDeck (ui/map_3d.py)

Modul ini saya dedikasikan untuk membangun layer geovisualisasi 3D interaktif
(Bab 14): gradasi warna termal, kolom Peta Prisma 3D UHI/pendinginan BGI, serta
layer ekstrusi poligon bangunan riil OpenStreetMap.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import pydeck as pdk

import config


def thermal_rgb(val: float, vmin: float, vmax: float) -> list[int]:
    """
    Saya mengonversi nilai suhu LST/SUHII menjadi gradasi warna RGBA (biru sejuk
    ke merah panas) untuk mewarnai setiap kolom prisma 3D di PyDeck.
    """
    t = float(np.clip((val - vmin) / max(vmax - vmin, 1e-6), 0.0, 1.0))
    if t < 0.35:
        f = t / 0.35
        return [int(30 + 45 * f), int(130 + 95 * f), int(230 - 70 * f), 215]
    if t < 0.70:
        f = (t - 0.35) / 0.35
        return [int(75 + 175 * f), int(225 - 50 * f), int(160 - 135 * f), 220]
    f = (t - 0.70) / 0.30
    return [int(250 - 25 * f), int(175 - 145 * f), int(25 - 10 * f), 235]


def build_3d_deck(
    df: pd.DataFrame,
    buildings_geojson: dict[str, Any],
    metric_col: str,
    exaggeration: float,
    pitch: int,
    show_prism: bool,
    show_buildings: bool,
    palette_mode: str = "thermal",
) -> pdk.Deck:
    """
    Saya menyusun scene peta 3D WebGL PyDeck yang memadukan Peta Prisma 3D
    intensitas panas/pendinginan (agregasi 60 m agar tetap halus di 60 FPS)
    dengan layer ekstrusi bangunan 3D riil OpenStreetMap.
    """
    layers = []

    if show_prism:
        agg = df.copy()
        agg["gr"] = agg["row"] // 2
        agg["gc"] = agg["col"] // 2
        g = agg.groupby(["gr", "gc"], as_index=False).agg(
            lat=("lat", "mean"),
            lon=("lon", "mean"),
            val=(metric_col, "mean"),
            lst=("LST_C", "mean"),
            ndvi=("NDVI", "mean"),
            elev=("Elevation_m", "mean"),
        )
        vmin = float(g["val"].quantile(0.03))
        vmax = float(g["val"].quantile(0.98))

        if palette_mode == "cooling":
            g["height_3d"] = np.clip(-g["val"], 0.0, 6.0) * 140.0 * exaggeration
            g["color"] = g["val"].apply(
                lambda v: [20, int(np.clip(120 + (-v) * 65, 120, 240)), int(np.clip(220 - (-v) * 20, 120, 240)), 215]
            )
        else:
            g["height_3d"] = np.clip(g["val"] - vmin + 0.3, 0.2, None) * 55.0 * exaggeration
            g["color"] = g["val"].apply(lambda v: thermal_rgb(v, vmin, vmax))

        g["tooltip_val"] = g["val"].round(2)
        g["tooltip_lst"] = g["lst"].round(2)
        g["tooltip_ndvi"] = g["ndvi"].round(3)
        g["tooltip_elev"] = g["elev"].round(1)

        layers.append(
            pdk.Layer(
                "ColumnLayer",
                data=g,
                get_position=["lon", "lat"],
                get_elevation="height_3d",
                elevation_scale=1,
                radius=28,
                get_fill_color="color",
                pickable=True,
                auto_highlight=True,
            )
        )

    if show_buildings and buildings_geojson.get("features"):
        layers.append(
            pdk.Layer(
                "GeoJsonLayer",
                data=buildings_geojson,
                extruded=True,
                wireframe=True,
                get_elevation="properties.height_m",
                elevation_scale=exaggeration,
                get_fill_color=[225, 232, 240, 195],
                get_line_color=[45, 65, 95, 210],
                pickable=True,
            )
        )

    view_state = pdk.ViewState(
        latitude=config.AOI_CENTER["lat"],
        longitude=config.AOI_CENTER["lon"],
        zoom=13.4,
        pitch=pitch,
        bearing=-20,
    )
    tooltip = {
        "html": "<b>Grid 60 m Depok</b><br/>Nilai Metrik: {tooltip_val}<br/>LST Aktual: {tooltip_lst} °C<br/>NDVI: {tooltip_ndvi} | Elevasi: {tooltip_elev} m",
        "style": {"backgroundColor": "#162032", "color": "white", "fontSize": "12px"},
    }
    return pdk.Deck(
        layers=layers,
        initial_view_state=view_state,
        map_style="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json",
        tooltip=tooltip,
    )
