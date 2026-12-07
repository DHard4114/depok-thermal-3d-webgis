"""
Nama          : Daffa Hardhan
NPM           : 2306161763
Program Studi : Teknik Komputer, Departemen Teknik Elektro, FTUI
Mata Kuliah   : Teknologi Geospasial — Tugas Pengganti UAS (TPUAS)
Modul         : Morfologi Perkotaan 3D & Infrastruktur Biru-Hijau (Bab 9, 12, 14)

Pada modul ini saya menarik data bangunan riil OpenStreetMap untuk koridor Kampus UI
dan Jalan Margonda Raya guna membangun layer ekstrusi bangunan 3D, menghitung kepadatan
tapak bangunan per sel 30 meter, serta mengukur jarak spasial (Euclidean Distance) tiap
piksel ke infrastruktur biru (Danau UI & sungai) dan hijau (Hutan Kota UI & vegetasi rapat).
"""

from __future__ import annotations

import json
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any

import numpy as np
from pyproj import Transformer
from rasterio.features import rasterize
from scipy.ndimage import distance_transform_edt
from shapely.geometry import Polygon

import config
from src.satellite_pipeline import save_geotiff


def _estimate_building_height_m(tags: dict[str, str]) -> float:
    """
    Saya mengestimasi tinggi bangunan nyata (dalam meter) dari atribut OpenStreetMap
    ('height' atau 'building:levels') agar model ekstrusi 3D di peta WebGIS
    mencerminkan perbedaan gedung tinggi Margonda, kampus UI, dan perumahan Beji.
    """
    raw_h = tags.get("height", "").replace("m", "").strip()
    if raw_h:
        try:
            h_val = float(raw_h.split()[0])
            if 2.5 <= h_val <= 200.0:
                return h_val
        except ValueError:
            pass

    raw_lvl = tags.get("building:levels", "").strip()
    if raw_lvl:
        try:
            levels = float(raw_lvl.split()[0])
            if 1.0 <= levels <= 60.0:
                return round(levels * 3.4, 1)
        except ValueError:
            pass

    btype = tags.get("building", "yes").lower()
    defaults = {
        "apartments": 32.0,
        "commercial": 16.0,
        "retail": 12.0,
        "university": 14.0,
        "college": 12.0,
        "school": 9.0,
        "hospital": 18.0,
        "office": 18.0,
        "hotel": 28.0,
        "mosque": 12.0,
        "house": 6.0,
        "residential": 6.5,
    }
    return defaults.get(btype, 7.5)


def fetch_osm_buildings_depok() -> list[dict[str, Any]]:
    """
    Saya mengambil poligon tapak bangunan nyata dari OpenStreetMap di sekitar
    koridor Universitas Indonesia, Beji, dan Jalan Margonda Raya melalui
    endpoint peta resmi OSM dalam beberapa sub-ubin kecil agar stabil dan cepat.
    """
    # Fokus sub-ubin inti Koridor UI - Margonda Raya (padat gedung & kampus)
    sub_bboxes = [
        (106.8220, -6.3730, 106.8365, -6.3590),  # Kampus UI, Danau Kenanga, Pondok Cina
        (106.8260, -6.3860, 106.8390, -6.3730),  # Koridor Margo City - Detos - Margonda
    ]
    buildings: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for min_lon, min_lat, max_lon, max_lat in sub_bboxes:
        url = f"{config.OSM_MAP_API_URL}?bbox={min_lon},{min_lat},{max_lon},{max_lat}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "DepokThermal3D-FTUI/1.0"})
            xml_bytes = urllib.request.urlopen(req, timeout=25).read()
            root = ET.fromstring(xml_bytes)
        except Exception as exc:
            print(f"[OSM] Peringatan sub-ubin ({min_lon},{min_lat}): {exc}")
            continue

        nodes = {
            n.attrib["id"]: (float(n.attrib["lon"]), float(n.attrib["lat"]))
            for n in root.findall("node")
        }
        for way in root.findall("way"):
            wid = way.attrib["id"]
            if wid in seen_ids:
                continue
            tags = {t.attrib["k"]: t.attrib["v"] for t in way.findall("tag")}
            if "building" not in tags:
                continue
            coords = [nodes[nd.attrib["ref"]] for nd in way.findall("nd") if nd.attrib["ref"] in nodes]
            if len(coords) < 4:
                continue
            if coords[0] != coords[-1]:
                coords.append(coords[0])
            seen_ids.add(wid)
            buildings.append({
                "id": wid,
                "name": tags.get("name", "Bangunan Tanpa Nama"),
                "building_type": tags.get("building", "yes"),
                "height_m": _estimate_building_height_m(tags),
                "polygon": coords,
            })

    # Simpan sebagai GeoJSON siap pakai untuk visualisasi PyDeck 3D (Bab 14)
    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "id": b["id"],
                    "name": b["name"],
                    "building_type": b["building_type"],
                    "height_m": b["height_m"],
                },
                "geometry": {"type": "Polygon", "coordinates": [b["polygon"]]},
            }
            for b in buildings
        ],
    }
    out_geojson = config.PROCESSED_DIR / "depok_buildings_3d.geojson"
    with open(out_geojson, "w", encoding="utf-8") as f:
        json.dump(geojson, f)

    print(f"[OSM] Berhasil mengambil {len(buildings)} poligon bangunan 3D riil Depok -> {out_geojson.name}")
    return buildings


def compute_bgi_and_morphology_rasters(
    land_cover: np.ndarray,
    ndbi: np.ndarray,
    buildings: list[dict[str, Any]],
    grid: dict[str, Any],
) -> dict[str, np.ndarray]:
    """
    Saya menghitung tiga fitur morfologi dan infrastruktur biru-hijau pada grid 30 m:
    1) Jarak Euclidean ke Badan Air / Infrastruktur Biru (dist_blue_m),
    2) Jarak Euclidean ke Vegetasi Rapat / Infrastruktur Hijau (dist_green_m),
    3) Indeks Kepadatan Bangunan & Aktivitas Urban (building_density_idx) berbasis
       tapak OSM yang dipadukan dengan kerapatan terbangun NDBI untuk cakupan penuh AOI.
    """
    # Jarak Euclidean (meter) ke piksel Badan Air (kelas 0) dan Vegetasi Rapat (kelas 1)
    blue_mask = land_cover == 0
    green_mask = land_cover == 1

    if np.any(blue_mask):
        dist_blue_m = (distance_transform_edt(~blue_mask) * config.TARGET_RES_M).astype(np.float32)
    else:
        dist_blue_m = np.full(land_cover.shape, 1500.0, dtype=np.float32)

    if np.any(green_mask):
        dist_green_m = (distance_transform_edt(~green_mask) * config.TARGET_RES_M).astype(np.float32)
    else:
        dist_green_m = np.full(land_cover.shape, 1500.0, dtype=np.float32)

    # Rasterisasi tapak bangunan 3D OSM (tinggi & footprint) ke grid UTM 48S
    transformer = Transformer.from_crs("EPSG:4326", config.TARGET_CRS, always_xy=True)
    shapes_height = []
    for b in buildings:
        utm_pts = [transformer.transform(lon, lat) for lon, lat in b["polygon"]]
        poly = Polygon(utm_pts)
        if poly.is_valid and not poly.is_empty:
            shapes_height.append((poly, float(b["height_m"])))

    if shapes_height:
        osm_height_raster = rasterize(
            shapes_height,
            out_shape=(grid["height"], grid["width"]),
            transform=grid["transform"],
            fill=0.0,
            dtype="float32",
            all_touched=True,
        )
    else:
        osm_height_raster = np.zeros((grid["height"], grid["width"]), dtype=np.float32)

    # Indeks intensitas urban gabungan (0-100): memadukan sinyal terbangun NDBI dan struktur OSM
    ndbi_norm = np.clip((ndbi + 0.35) / 0.70, 0.0, 1.0)
    osm_bonus = np.clip(osm_height_raster / 30.0, 0.0, 1.0) * 0.25
    urban_intensity = np.clip((ndbi_norm * 0.75 + osm_bonus) * 100.0, 0.0, 100.0).astype(np.float32)

    for name, arr in [
        ("dist_blue_m", dist_blue_m),
        ("dist_green_m", dist_green_m),
        ("osm_building_height_m", osm_height_raster),
        ("urban_intensity_idx", urban_intensity),
    ]:
        save_geotiff(arr, config.PROCESSED_DIR / f"depok_{name}.tif", grid)

    return {
        "dist_blue_m": dist_blue_m,
        "dist_green_m": dist_green_m,
        "osm_height_m": osm_height_raster,
        "urban_intensity": urban_intensity,
    }
