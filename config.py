"""
Nama          : Daffa Hardhan
NPM           : 2306161763
Program Studi : Teknik Komputer, Departemen Teknik Elektro, FTUI
Mata Kuliah   : Teknologi Geospasial — Tugas Pengganti UAS (TPUAS)
Modul         : Konfigurasi Global Proyek Depok Thermal-3D WebGIS

Pada modul ini saya memusatkan seluruh parameter spasial, batas wilayah kajian
(Area of Interest), konstanta kalibrasi radiometrik resmi USGS Landsat Collection 2
Level-2, serta lokasi penyimpanan berkas keluaran agar seluruh pipeline konsisten
dan mudah direproduksi.
"""

from pathlib import Path

# Struktur direktori proyek
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
FIGURES_DIR = DATA_DIR / "figures"
EXPORT_DIR = DATA_DIR / "exports"

for _folder in (RAW_DIR, PROCESSED_DIR, FIGURES_DIR, EXPORT_DIR):
    _folder.mkdir(parents=True, exist_ok=True)

# Area of Interest (AOI): Koridor Margonda Raya - Beji - Kampus UI - Sungai Ciliwung, Kota Depok
# Format: [min_lon, min_lat, max_lon, max_lat] dalam WGS84 (EPSG:4326)
AOI_BBOX_WGS84 = [106.8080, -6.3950, 106.8520, -6.3480]
AOI_CENTER = {"lat": -6.3715, "lon": 106.8300}

# Sistem referensi koordinat metrik lokal (UTM Zona 48 Selatan — Jawa Barat / Depok)
TARGET_CRS = "EPSG:32748"
TARGET_RES_M = 30.0  # Resolusi grid analisis utama (selaras Landsat 8/9 & Copernicus DEM 30 m)

# Titik acuan penting di wilayah kajian untuk profil elevasi, viewshed, dan evaluasi zona
LANDMARKS = {
    "Hutan Kota & Danau Kenanga UI": (-6.3626, 106.8272),
    "Stasiun Pondok Cina / Koridor Margonda": (-6.3689, 106.8322),
    "Margo City & Depok Town Square": (-6.3728, 106.8342),
    "Balai Kota Depok (Margonda)": (-6.3921, 106.8224),
    "Lembah Sungai Ciliwung (Kemiri Muka)": (-6.3735, 106.8425),
    "Menara Sensor Mikroklimat (Rekomendasi UI)": (-6.3645, 106.8285),
}

# Endpoint layanan cloud geospasial terbuka (Bab 15: Cloud-Native Geospatial)
MPC_STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
MPC_DATA_URL = "https://planetarycomputer.microsoft.com/api/data/v1"
OPEN_METEO_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
OSM_MAP_API_URL = "https://api.openstreetmap.org/api/0.6/map"

# Konstanta kalibrasi resmi USGS Landsat Collection 2 Level-2
LANDSAT_SR_SCALE = 0.0000275
LANDSAT_SR_OFFSET = -0.2
LANDSAT_ST_SCALE = 0.00341802
LANDSAT_ST_OFFSET = 149.0
KELVIN_TO_CELSIUS = 273.15

# Rentang pencarian citra satelit dengan ambang tutupan awan rendah
SEARCH_START_DATE = "2026-06-01"
SEARCH_END_DATE = "2026-12-01"
MAX_CLOUD_COVER_LANDSAT = 20.0
MAX_CLOUD_COVER_SENTINEL = 15.0

# Parameter visualisasi Hillshade (Bab 13)
HILLSHADE_SUN_ALTITUDE_DEG = 45.0
HILLSHADE_SUN_AZIMUTH_DEG = 315.0

# Parameter pemodelan Machine Learning (Bab 15)
RANDOM_STATE = 42
CV_FOLDS = 5
