"""
Nama          : Daffa Hardhan
NPM           : 2306161763
Program Studi : Teknik Komputer, Departemen Teknik Elektro, FTUI
Mata Kuliah   : Teknologi Geospasial — Tugas Pengganti UAS (TPUAS)
Modul         : Akuisisi & Pemrosesan Citra Satelit Multispektral (Bab 9, 10, 11, 12, 15)

Modul ini saya rancang untuk mengambil data satelit riil Kota Depok secara langsung
melalui antarmuka cloud-native STAC (Microsoft Planetary Computer) tanpa perlu
mengunduh satu scene penuh berukuran gigabyte. Saya mengolah Landsat 8/9 Collection 2
Level-2 (30 m + kanal termal Band 10) bersama Sentinel-2 L2A (10 m) serta data
meteorologi historis Open-Meteo untuk validasi suhu udara permukaan.
"""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
import requests
from PIL import Image
from pyproj import Transformer
from rasterio.io import MemoryFile
from rasterio.transform import from_bounds
from rasterio.warp import Resampling, reproject

import config


def _post_stac_search(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """
    Saya mengirim kueri pencarian JSON ke endpoint STAC Planetary Computer
    untuk menemukan daftar scene satelit yang mencakup batas wilayah Depok.
    """
    req = urllib.request.Request(
        f"{config.MPC_STAC_URL}/search",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "DepokThermal3D/1.0"},
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("features", [])


def build_reference_grid() -> dict[str, Any]:
    """
    Saya membentuk grid referensi metrik seragam dalam proyeksi UTM Zona 48S
    (EPSG:32748) beresolusi 30 meter agar seluruh layer Landsat, Sentinel-2,
    DEM, dan fitur OpenStreetMap sejajar piksel demi piksel.
    """
    transformer = Transformer.from_crs("EPSG:4326", config.TARGET_CRS, always_xy=True)
    min_lon, min_lat, max_lon, max_lat = config.AOI_BBOX_WGS84
    min_x, min_y = transformer.transform(min_lon, min_lat)
    max_x, max_y = transformer.transform(max_lon, max_lat)

    width = int(round((max_x - min_x) / config.TARGET_RES_M))
    height = int(round((max_y - min_y) / config.TARGET_RES_M))
    transform = from_bounds(min_x, min_y, max_x, max_y, width, height)

    return {
        "crs": config.TARGET_CRS,
        "width": width,
        "height": height,
        "transform": transform,
        "bounds_utm": (min_x, min_y, max_x, max_y),
    }


def _read_cog_to_grid(
    collection: str,
    item_id: str,
    asset_key: str,
    grid: dict[str, Any],
    resampling: Resampling = Resampling.bilinear,
    res_factor: int = 1,
) -> np.ndarray:
    """
    Saya meminta potongan raster Cloud-Optimized GeoTIFF (COG) khusus batas Depok
    secara server-side melalui Planetary Computer Data API (TiTiler /item/bbox),
    lalu membukanya di memori dan memproyeksikannya ke grid target UTM 48S.
    Penambahan margin 0.003 derajat saya lakukan agar tidak muncul piksel tepi NaN
    saat proyeksi ulang, sementara res_factor=3 menjaga ketajaman 10 m Sentinel-2.
    """
    pad = 0.003
    min_lon, min_lat, max_lon, max_lat = config.AOI_BBOX_WGS84
    bbox_str = f"{min_lon - pad:.5f},{min_lat - pad:.5f},{max_lon + pad:.5f},{max_lat + pad:.5f}"
    url = f"{config.MPC_DATA_URL}/item/bbox/{bbox_str}.tif"
    params = {
        "collection": collection,
        "item": item_id,
        "assets": asset_key,
    }
    resp = requests.get(
        url,
        params=params,
        headers={"User-Agent": "DepokThermal3D/1.0"},
        timeout=60,
    )
    resp.raise_for_status()

    dst_w = grid["width"] * res_factor
    dst_h = grid["height"] * res_factor
    min_x, min_y, max_x, max_y = grid["bounds_utm"]
    dst_transform = from_bounds(min_x, min_y, max_x, max_y, dst_w, dst_h)
    dst = np.full((dst_h, dst_w), np.nan, dtype=np.float32)

    with MemoryFile(resp.content) as memfile:
        with memfile.open() as src:
            reproject(
                source=rasterio.band(src, 1),
                destination=dst,
                src_transform=src.transform,
                src_crs=src.crs,
                dst_transform=dst_transform,
                dst_crs=grid["crs"],
                dst_nodata=np.nan,
                resampling=resampling,
            )
    return dst


def save_geotiff(array: np.ndarray, path: Path, grid: dict[str, Any], res_factor: int = 1) -> None:
    """
    Saya menyimpan array hasil perhitungan raster (seperti LST, NDVI, atau DEM)
    ke format GeoTIFF tergeoreferensi agar dapat dibuka ulang di QGIS atau aplikasi lain.
    """
    dst_w = grid["width"] * res_factor
    dst_h = grid["height"] * res_factor
    min_x, min_y, max_x, max_y = grid["bounds_utm"]
    transform = from_bounds(min_x, min_y, max_x, max_y, dst_w, dst_h)

    profile = {
        "driver": "GTiff",
        "height": dst_h,
        "width": dst_w,
        "count": 1,
        "dtype": "float32",
        "crs": grid["crs"],
        "transform": transform,
        "nodata": np.nan,
        "compress": "deflate",
    }
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(array.astype(np.float32), 1)


def _stretch_rgb(r: np.ndarray, g: np.ndarray, b: np.ndarray, out_path: Path) -> None:
    """
    Saya menerapkan peregangan kontras linier 2% hingga 98% pada tiga kanal spektral
    (serupa Enhancement Clip 2% of Tails di MultiSpec Bab 11) lalu menyimpannya sebagai PNG.
    """
    channels = []
    for band in (r, g, b):
        valid = band[np.isfinite(band)]
        if valid.size == 0:
            channels.append(np.zeros_like(band, dtype=np.uint8))
            continue
        p2, p98 = np.percentile(valid, (2, 98))
        denom = max(float(p98 - p2), 1e-6)
        norm = np.clip((np.nan_to_num(band, nan=p2) - p2) / denom * 255.0, 0, 255).astype(np.uint8)
        channels.append(norm)
    rgb = np.stack(channels, axis=2)
    Image.fromarray(rgb).save(out_path)


def _compute_aoi_cloud_fraction(item_id: str) -> float:
    """
    Saya memeriksa bitmask resmi USGS Landsat QA_PIXEL (CFMask) khusus di dalam
    batas AOI Kota Depok untuk menghitung persentase piksel awan, cirrus, dan
    bayangan awan secara lokal (bukan rata-rata satu scene 185 km x 185 km).
    """
    min_lon, min_lat, max_lon, max_lat = config.AOI_BBOX_WGS84
    bbox_str = f"{min_lon:.5f},{min_lat:.5f},{max_lon:.5f},{max_lat:.5f}"
    url = f"{config.MPC_DATA_URL}/item/bbox/{bbox_str}.tif"
    resp = requests.get(
        url,
        params={"collection": "landsat-c2-l2", "item": item_id, "assets": "qa_pixel"},
        headers={"User-Agent": "DepokThermal3D/1.0"},
        timeout=25,
    )
    resp.raise_for_status()
    with MemoryFile(resp.content) as memfile:
        with memfile.open() as src:
            qa = src.read(1)
    # Bit 1: Dilated Cloud, Bit 2: Cirrus, Bit 3: Cloud, Bit 4: Cloud Shadow
    cloud_mask = (qa & 0b11110) > 0
    return float(np.mean(cloud_mask) * 100.0)


def fetch_landsat_depok(grid: dict[str, Any]) -> dict[str, Any]:
    """
    Saya mencari scene Landsat 8/9 Collection 2 Level-2 yang benar-benar bebas awan
    di atas AOI Depok melalui audit bitmask QA_PIXEL (CFMask), melakukan kalibrasi
    reflektansi permukaan dan suhu permukaan (LST Band 10), lalu menghitung indeks
    spektral NDVI, NDBI, NDWI, MNDWI serta klasifikasi tutupan lahan 4 kelas.
    """
    features = _post_stac_search({
        "collections": ["landsat-c2-l2"],
        "bbox": config.AOI_BBOX_WGS84,
        "datetime": f"{config.SEARCH_START_DATE}/{config.SEARCH_END_DATE}",
        "query": {
            "eo:cloud_cover": {"lt": config.MAX_CLOUD_COVER_LANDSAT},
            "platform": {"in": ["landsat-8", "landsat-9"]},
        },
        "limit": 20,
    })
    if not features:
        raise RuntimeError("Tidak ditemukan scene Landsat 8/9 bebas awan untuk AOI Depok.")

    # Saya mengaudit tutupan awan lokal (AOI Depok) memakai QA_PIXEL agar tidak terkecoh
    # awan kumulus lokal pada scene yang nilai cloud cover globalnya rendah.
    scored: list[tuple[float, float, dict[str, Any]]] = []
    for feat in features:
        try:
            aoi_cc = _compute_aoi_cloud_fraction(feat["id"])
        except Exception:
            aoi_cc = 100.0
        # Prioritaskan AOI cloud terendah, lalu pilih Landsat-9 / tanggal dekat awal September (selaras Sentinel-2)
        platform_rank = 0.0 if feat["properties"].get("platform") == "landsat-9" else 0.5
        scored.append((round(aoi_cc, 2), platform_rank + float(feat["properties"].get("eo:cloud_cover", 100.0)) * 0.01, feat))
        if aoi_cc == 0.0 and feat["properties"].get("platform") == "landsat-9":
            break

    scored.sort(key=lambda item: (item[0], item[1]))
    aoi_cloud_pct, _, best = scored[0]
    props = best["properties"]
    print(
        f"[Landsat] Scene terpilih: {best['id']} | Tanggal: {props['datetime'][:10]} "
        f"| Awan Scene: {props.get('eo:cloud_cover')}% | Awan AOI Depok (QA_PIXEL): {aoi_cloud_pct:.2f}%"
    )

    band_keys = ["blue", "green", "red", "nir08", "swir16", "swir22", "lwir11"]
    raw_bands = {
        k: _read_cog_to_grid("landsat-c2-l2", best["id"], k, grid)
        for k in band_keys
    }
    qa_grid = _read_cog_to_grid(
        "landsat-c2-l2", best["id"], "qa_pixel", grid, resampling=Resampling.nearest
    ).astype(np.uint16)
    clear_mask = (qa_grid & 0b11110) == 0

    # Kalibrasi Surface Reflectance resmi USGS C2 L2
    sr = {}
    for k in ("blue", "green", "red", "nir08", "swir16", "swir22"):
        arr = raw_bands[k] * config.LANDSAT_SR_SCALE + config.LANDSAT_SR_OFFSET
        arr = np.clip(arr, 0.0, 1.0)
        sr[k] = np.where(clear_mask, arr, np.nan).astype(np.float32)

    # Kalibrasi Surface Temperature Band 10 (ST_B10 / lwir11) ke derajat Celcius
    lwir = raw_bands["lwir11"]
    lst_k = np.where((lwir > 0) & clear_mask, lwir * config.LANDSAT_ST_SCALE + config.LANDSAT_ST_OFFSET, np.nan)
    lst_c = lst_k - config.KELVIN_TO_CELSIUS
    # Filter nilai anomali fisik di luar rentang suhu permukaan daratan tropis
    lst_c = np.where((lst_c >= 20.0) & (lst_c <= 55.0), lst_c, np.nan).astype(np.float32)

    # Indeks Spektral (Bab 10): NDVI, NDBI, NDWI, dan MNDWI (Xu 2006) untuk badan air perkotaan
    eps = 1e-6
    ndvi = ((sr["nir08"] - sr["red"]) / (sr["nir08"] + sr["red"] + eps)).astype(np.float32)
    ndbi = ((sr["swir16"] - sr["nir08"]) / (sr["swir16"] + sr["nir08"] + eps)).astype(np.float32)
    ndwi = ((sr["green"] - sr["nir08"]) / (sr["green"] + sr["nir08"] + eps)).astype(np.float32)
    mndwi = ((sr["green"] - sr["swir16"]) / (sr["green"] + sr["swir16"] + eps)).astype(np.float32)

    # Klasifikasi Tutupan Lahan 4 Kelas berbasis ambang spektral fisik (Bab 10)
    # 0: Badan Air (Blue), 1: Vegetasi Rapat (Green), 2: Lahan Terbuka/Vegetasi Jarang, 3: Terbangun (Built-up)
    land_cover = np.full(ndvi.shape, 2, dtype=np.int16)
    land_cover[ndvi >= 0.45] = 1
    land_cover[(ndbi > 0.0) & (ndvi < 0.35)] = 3
    land_cover[((mndwi > 0.0) & (ndvi < 0.20)) | ((ndwi > 0.02) & (ndvi < 0.15))] = 0

    # Hitung Surface Urban Heat Island Intensity (SUHII) relatif terhadap suhu rerata kawasan BGI (Air + Vegetasi Rapat)
    bgi_mask = (land_cover == 0) | (land_cover == 1)
    bgi_ref_lst = float(np.nanmean(lst_c[bgi_mask])) if np.any(bgi_mask & np.isfinite(lst_c)) else float(np.nanpercentile(lst_c, 15))
    suhii = (lst_c - bgi_ref_lst).astype(np.float32)

    # Simpan GeoTIFF hasil olahan
    for name, arr in [("lst_c", lst_c), ("suhii", suhii), ("ndvi", ndvi), ("ndbi", ndbi), ("ndwi", ndwi), ("land_cover", land_cover.astype(np.float32))]:
        save_geotiff(arr, config.PROCESSED_DIR / f"depok_{name}.tif", grid)

    # Simpan 3 komposit RGB klasik Bab 11 untuk tampilan WebGIS & makalah
    _stretch_rgb(sr["red"], sr["green"], sr["blue"], config.PROCESSED_DIR / "comp_landsat_432_natural.png")
    _stretch_rgb(sr["nir08"], sr["red"], sr["green"], config.PROCESSED_DIR / "comp_landsat_543_cir.png")
    _stretch_rgb(sr["swir22"], sr["nir08"], sr["green"], config.PROCESSED_DIR / "comp_landsat_753_urban.png")

    meta = {
        "scene_id": best["id"],
        "platform": props.get("platform"),
        "acquisition_date": props["datetime"][:10],
        "acquisition_time_utc": props["datetime"][11:19],
        "cloud_cover_pct": round(float(props.get("eo:cloud_cover", 0.0)), 2),
        "aoi_cloud_cover_pct": round(float(aoi_cloud_pct), 2),
        "wrs_path": props.get("landsat:wrs_path"),
        "wrs_row": props.get("landsat:wrs_row"),
        "bgi_reference_lst_c": round(bgi_ref_lst, 2),
        "lst_min_c": round(float(np.nanmin(lst_c)), 2),
        "lst_mean_c": round(float(np.nanmean(lst_c)), 2),
        "lst_max_c": round(float(np.nanmax(lst_c)), 2),
        "suhii_max_c": round(float(np.nanmax(suhii)), 2),
    }

    return {
        "meta": meta,
        "sr": sr,
        "lst_c": lst_c,
        "suhii": suhii,
        "ndvi": ndvi,
        "ndbi": ndbi,
        "ndwi": ndwi,
        "land_cover": land_cover,
    }


def fetch_sentinel2_highres(grid: dict[str, Any]) -> dict[str, Any]:
    """
    Saya menarik citra Sentinel-2 Level-2A beresolusi 10 meter (Bab 9 & Bab 11)
    untuk menyediakan citra inspeksi visual resolusi lebih tajam dibandingkan Landsat 30 m
    serta memverifikasi detail batas Danau UI dan koridor Margonda.
    """
    features = _post_stac_search({
        "collections": ["sentinel-2-l2a"],
        "bbox": config.AOI_BBOX_WGS84,
        "datetime": f"{config.SEARCH_START_DATE}/{config.SEARCH_END_DATE}",
        "query": {"eo:cloud_cover": {"lt": config.MAX_CLOUD_COVER_SENTINEL}},
        "limit": 10,
    })
    if not features:
        raise RuntimeError("Tidak ditemukan scene Sentinel-2 L2A bebas awan untuk AOI Depok.")

    best = min(features, key=lambda f: f["properties"].get("eo:cloud_cover", 100.0))
    props = best["properties"]
    assets = best["assets"]
    print(f"[Sentinel-2] Scene terpilih: {best['id']} | Tanggal: {props['datetime'][:10]} | Awan: {props.get('eo:cloud_cover'):.2f}%")

    # res_factor=3 mengubah grid 30 m menjadi grid 10 m murni sesuai resolusi asli Sentinel-2
    b04 = _read_cog_to_grid("sentinel-2-l2a", best["id"], "B04", grid, res_factor=3) / 10000.0
    b03 = _read_cog_to_grid("sentinel-2-l2a", best["id"], "B03", grid, res_factor=3) / 10000.0
    b02 = _read_cog_to_grid("sentinel-2-l2a", best["id"], "B02", grid, res_factor=3) / 10000.0
    b08 = _read_cog_to_grid("sentinel-2-l2a", best["id"], "B08", grid, res_factor=3) / 10000.0

    ndvi_10m = ((b08 - b04) / (b08 + b04 + 1e-6)).astype(np.float32)
    save_geotiff(ndvi_10m, config.PROCESSED_DIR / "depok_sentinel2_ndvi_10m.tif", grid, res_factor=3)

    _stretch_rgb(b04, b03, b02, config.PROCESSED_DIR / "comp_sentinel2_10m_natural.png")
    _stretch_rgb(b08, b04, b03, config.PROCESSED_DIR / "comp_sentinel2_10m_cir.png")

    return {
        "meta": {
            "scene_id": best["id"],
            "platform": props.get("platform"),
            "acquisition_date": props["datetime"][:10],
            "cloud_cover_pct": round(float(props.get("eo:cloud_cover", 0.0)), 2),
            "spatial_resolution_m": 10,
        },
        "ndvi_10m": ndvi_10m,
    }


def fetch_meteorological_context(acquisition_date: str) -> dict[str, Any]:
    """
    Saya mengambil data cuaca historis harian dan per jam Kota Depok dari Open-Meteo
    Archive API tepat pada tanggal perekaman satelit Landsat (Bab 12 & validasi lapangan)
    untuk membandingkan suhu permukaan tanah (LST) terhadap suhu udara ambien (T_air).
    """
    lat = config.AOI_CENTER["lat"]
    lon = config.AOI_CENTER["lon"]
    url = (
        f"{config.OPEN_METEO_ARCHIVE_URL}?latitude={lat}&longitude={lon}"
        f"&start_date={acquisition_date}&end_date={acquisition_date}"
        "&hourly=temperature_2m,relative_humidity_2m,wind_speed_10m,shortwave_radiation"
        "&timezone=Asia%2FJakarta"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "DepokThermal3D/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    hourly = data.get("hourly", {})
    # Lintasan siang Landsat 8/9 di atas Depok berada pada pukul 10:00 WIB (indeks 10)
    idx_overpass = 10
    return {
        "date": acquisition_date,
        "overpass_hour_wib": "10:00 WIB",
        "air_temp_overpass_c": hourly.get("temperature_2m", [None])[idx_overpass],
        "air_temp_daily_max_c": max(t for t in hourly.get("temperature_2m", [0]) if t is not None),
        "air_temp_daily_min_c": min(t for t in hourly.get("temperature_2m", [0]) if t is not None),
        "rh_overpass_pct": hourly.get("relative_humidity_2m", [None])[idx_overpass],
        "wind_speed_overpass_kmh": hourly.get("wind_speed_10m", [None])[idx_overpass],
        "solar_rad_overpass_wm2": hourly.get("shortwave_radiation", [None])[idx_overpass],
        "hourly_temp_c": hourly.get("temperature_2m", []),
        "hourly_times": hourly.get("time", []),
    }
