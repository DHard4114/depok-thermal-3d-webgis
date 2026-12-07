"""
Nama          : Daffa Hardhan
NPM           : 2306161763
Program Studi : Teknik Komputer, Departemen Teknik Elektro, FTUI
Mata Kuliah   : Teknologi Geospasial — Tugas Pengganti UAS (TPUAS)
Modul         : Ekspor 3D Prism Map UHI ke Format Google Earth KMZ (Bab 14)

Modul ini saya buat untuk mengekspor hasil analisis Surface Urban Heat Island (SUHII)
Kota Depok menjadi Peta Prisma 3D (3D Prism Map) dalam format KMZ standar OGC.
Setiap sel grid diekstrusi secara vertikal sesuai intensitas panasnya dan diberi warna
termal sehingga dapat langsung dibuka dan dieksplorasi 3D di Google Earth Pro.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

import config


def _thermal_kml_color(suhii_c: float, vmin: float, vmax: float) -> str:
    """
    Saya memetakan nilai intensitas UHI ke kode warna KML format AABBGGRR
    (biru sejuk untuk kawasan Blue-Green Infrastructure hingga merah pekat
    untuk titik panas tertinggi di koridor Margonda).
    """
    t = float(np.clip((suhii_c - vmin) / max(vmax - vmin, 1e-6), 0.0, 1.0))
    if t < 0.33:
        f = t / 0.33
        r, g, b = int(35 + 40 * f), int(125 + 100 * f), int(225 - 65 * f)
    elif t < 0.66:
        f = (t - 0.33) / 0.33
        r, g, b = int(75 + 175 * f), int(225 - 45 * f), int(160 - 130 * f)
    else:
        f = (t - 0.66) / 0.34
        r, g, b = int(250 - 30 * f), int(180 - 150 * f), int(30 - 10 * f)
    return f"cc{b:02x}{g:02x}{r:02x}"


def export_uhi_prism_kmz(
    df: pd.DataFrame,
    out_kmz: Path | None = None,
    step_cells: int = 4,
    exaggeration_m_per_c: float = 35.0,
) -> Path:
    """
    Saya menggabungkan piksel 30 m menjadi blok prisma 120 m x 120 m (step_cells=4)
    agar berkas KMZ ringan namun tetap detail saat dirender di Google Earth Pro.
    Tinggi ekstrusi prisma sebanding dengan intensitas panas di atas suhu minimum.
    """
    if out_kmz is None:
        out_kmz = config.EXPORT_DIR / "Depok_UHI_3D_Prism.kmz"

    df_agg = df.copy()
    df_agg["brow"] = df_agg["row"] // step_cells
    df_agg["bcol"] = df_agg["col"] // step_cells
    grouped = (
        df_agg.groupby(["brow", "bcol"], as_index=False)
        .agg(
            lat=("lat", "mean"),
            lon=("lon", "mean"),
            lst_c=("LST_C", "mean"),
            suhii_c=("SUHII_C", "mean"),
            ndvi=("NDVI", "mean"),
            ndbi=("NDBI", "mean"),
            elev_m=("Elevation_m", "mean"),
        )
    )

    vmin = float(grouped["suhii_c"].quantile(0.05))
    vmax = float(grouped["suhii_c"].quantile(0.98))
    d_lat = 0.00050 * (step_cells / 4.0)
    d_lon = 0.00050 * (step_cells / 4.0)

    placemarks = []
    for _, row in grouped.iterrows():
        h_m = max(8.0, (float(row["suhii_c"]) - vmin + 0.5) * exaggeration_m_per_c)
        col_kml = _thermal_kml_color(float(row["suhii_c"]), vmin, vmax)
        la, lo = float(row["lat"]), float(row["lon"])
        coords = (
            f"{lo - d_lon:.6f},{la - d_lat:.6f},{h_m:.1f} "
            f"{lo + d_lon:.6f},{la - d_lat:.6f},{h_m:.1f} "
            f"{lo + d_lon:.6f},{la + d_lat:.6f},{h_m:.1f} "
            f"{lo - d_lon:.6f},{la + d_lat:.6f},{h_m:.1f} "
            f"{lo - d_lon:.6f},{la - d_lat:.6f},{h_m:.1f}"
        )
        desc = (
            f"LST: {row['lst_c']:.2f} C | SUHII: {row['suhii_c']:+.2f} C | "
            f"NDVI: {row['ndvi']:.3f} | NDBI: {row['ndbi']:.3f} | Elevasi: {row['elev_m']:.1f} m"
        )
        placemarks.append(
            f"""    <Placemark>
      <name>UHI {row['lst_c']:.1f} C</name>
      <description>{desc}</description>
      <Style>
        <LineStyle><color>55222222</color><width>0.6</width></LineStyle>
        <PolyStyle><color>{col_kml}</color></PolyStyle>
      </Style>
      <Polygon>
        <extrude>1</extrude>
        <altitudeMode>relativeToGround</altitudeMode>
        <outerBoundaryIs><LinearRing><coordinates>{coords}</coordinates></LinearRing></outerBoundaryIs>
      </Polygon>
    </Placemark>"""
        )

    kml_text = f"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
  <Document>
    <name>Depok 3D UHI Prism Map (2306161763)</name>
    <description>Peta Prisma 3D Intensitas Urban Heat Island Kota Depok (Koridor Margonda - Kampus UI) berbasis Landsat 8/9 &amp; Copernicus DEM oleh Daffa Hardhan (2306161763).</description>
    <LookAt>
      <longitude>{config.AOI_CENTER['lon']}</longitude>
      <latitude>{config.AOI_CENTER['lat']}</latitude>
      <altitude>0</altitude>
      <heading>-25</heading>
      <tilt>58</tilt>
      <range>5200</range>
      <altitudeMode>relativeToGround</altitudeMode>
    </LookAt>
{chr(10).join(placemarks)}
  </Document>
</kml>
"""

    with zipfile.ZipFile(out_kmz, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("doc.kml", kml_text.encode("utf-8"))

    print(f"[KMZ] Berhasil mengekspor {len(placemarks)} blok prisma 3D UHI -> {out_kmz.name}")
    return out_kmz
