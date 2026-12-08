# Depok Thermal-3D Cloud WebGIS

**Nama:** Daffa Hardhan  
**NPM:** 2306161763  
**Program Studi:** Teknik Komputer, Departemen Teknik Elektro, Fakultas Teknik Universitas Indonesia (FTUI)  
**Mata Kuliah:** Teknologi Geospasial — Tugas Pengganti UAS (TPUAS)  
**Repositori:** https://github.com/DHard4114/depok-thermal-3d-webgis  
**Video Presentasi & Demo (YouTube Unlisted):** https://youtu.be/b_VBAb1RjV8

---

## Pratinjau Aplikasi WebGIS 3D Interaktif

| Geovisualisasi 3D Prisma UHI + Bangunan OSM (Tab 04) | Inspeksi Multispektral Sentinel-2C 10 m & NDVI (Tab 01) |
|---|---|
| ![Depok Thermal-3D WebGIS Tab 04](docs/images/SS_WebGIS_3D_Tab4.png) | ![Depok Thermal-3D WebGIS Tab 01](docs/images/SS_WebGIS_Tab1_Multispectral.png) |

---

## Ringkasan Penelitian & Validasi *Research Gap* (Scopus AI)

Aplikasi **Depok Thermal-3D Cloud WebGIS** ini saya bangun berdasarkan identifikasi *research gap* nyata dari **Scopus AI** (akses institusional Universitas Indonesia) dan 12 publikasi jurnal Q1/Scopus terverifikasi terkait *Surface Urban Heat Island* (SUHI), *Land Surface Temperature* (LST), *Digital Elevation Model* (DEM), *3D WebGIS*, *Explainable Machine Learning*, dan *Blue-Green Infrastructure* (BGI) di kota tropis. Lokasi kajian mencakup **Koridor Margonda Raya, Kecamatan Beji, Kampus Universitas Indonesia, dan Lembah Sungai Ciliwung, Kota Depok** (`[106.8080, -6.3950, 106.8520, -6.3480]`, UTM 48S `EPSG:32748`).

### Matriks Keterlacakan Jujur terhadap *Gap* Scopus AI
Saya memisahkan secara transparan antara *gap* yang **terjawab penuh oleh implementasi sistem** dan *gap* yang **terjawab parsial** (dicatat jujur sebagai limitasi dan arah riset lanjutan):

| Gap / Tema Scopus AI | Status | Implementasi Nyata & Bukti Terverifikasi |
|---|---|---|
| **Integrasi Multi-Sensor (Landsat + Sentinel-2 + DEM + 3D WebGIS)** | **Terjawab Penuh** | Harmonisasi Landsat 9 C2 L2 (30 m + Termal Band 10), Sentinel-2C L2A (10 m), Copernicus DEM GLO-30 (30 m), dan 5.809 poligon bangunan 3D OSM ke satu grid metrik `EPSG:32748` (28.199 piksel valid; korelasi NDVI lintas sensor S2-L9 $r = 0{,}9295$). |
| **Kendala Tutupan Awan di Wilayah Tropis** | **Terjawab (Level Seleksi Citra)** | Audit bitmask USGS `QA_PIXEL` (CFMask) khusus di dalam batas AOI Depok sehingga memperoleh 3 tanggal Landsat 8/9 bebas awan 0,00% lokal (`2026-08-29`, `2026-09-06`, `2026-10-16`) serta pasangan utama Landsat 9 (`2026-09-06`) dan Sentinel-2C awan 0,06% (`2026-09-05`). |
| **Pemanfaatan DEM & Morfologi Vertikal 3D** | **Terjawab Penuh** | Perhitungan *Slope*, *Aspect*, *Hillshade* (45°/315°), transek *Elevation Profile* vs LST (UI ke Margonda hingga Lembah Ciliwung), *Viewshed 3D* menara sensor IoT, serta ekstraksi tinggi 3D bangunan OSM sebagai fitur model. |
| **Visualisasi 3D WebGIS & Dukungan Kebijakan (*Scenario Analysis*)** | **Terjawab Penuh** | Peta Prisma 3D WebGL interaktif (PyDeck) + ekstrusi 5.809 bangunan 3D OSM + kontrol *Vertical Exaggeration* & *Pitch* + ekspor `Depok_UHI_3D_Prism.kmz` (1.804 blok prisma untuk Google Earth Pro) + simulator *what-if* BGI. |
| **Analitik Lanjutan (*Explainable AI*) & Pendinginan Sinergis BGI** | **Terjawab Penuh** | Benchmark 5-Fold CV (Random Forest $R^2 = 0{,}8614$, RMSE $1{,}091\text{ °C}$ vs OLS $R^2 = 0{,}6958$), uji *Spatial Block 4-Kuadran CV* bebas *spatial leakage* (Random Forest unggul $R^2 = 0{,}5358$), interpretasi fisik **TreeSHAP**, dan kuantifikasi mitigasi BGI. |
| **Aksesibilitas & Pemrosesan Data Skala Besar** | **Terjawab Penuh** | Arsitektur *Cloud-Native Geospatial* menggunakan Planetary Computer STAC + TiTiler `/item/bbox` (*server-side COG cropping* tanpa mengunduh scene bergigabyte). |
| **Validasi Lapangan (*In-Situ Ground Sensors*)** | **Parsial *(Limitasi Jujur)*** | Belum memasang jaringan termometer fisik di lapangan; divalidasi dengan data meteorologi historis **Open-Meteo Archive** tepat jam lintasan satelit 10:00 WIB (31,9 °C, RH 43%, radiasi 725 W/m²) dan dilengkapi *Viewshed 3D* untuk perencanaan lokasi menara sensor IoT masa depan. |
| **Dinamika Multi-Musim & UHI Malam (*Nighttime LST*)** | **Parsial *(Limitasi Jujur)*** | Stabilitas spasial telah diverifikasi pada 3 tanggal bebas awan musim kemarau ($r = 0{,}9089\text{--}0{,}9582$); pemantauan lintas musim hujan-kemarau dan LST malam (ECOSTRESS/MODIS) menjadi arah riset lanjutan. |

---

## Cakupan Lengkap Materi Pasca-UTS (Shellito Bab 9–15)

| Bab | Topik Buku Shellito | Implementasi Modul & Tab WebGIS |
|---|---|---|
| **Bab 9** | Citra Resolusi Tinggi & Interpretasi Visual | Sentinel-2C 10 m (*Natural Color* & *CIR*) + 5.809 tapak bangunan OSM pada **Tab 01** (`src/satellite_pipeline.py`, `src/urban_morphology.py`) |
| **Bab 10** | Spektrum EM, Indeks Spektral & Klasifikasi | Kalibrasi reflektansi USGS C2 L2, `NDVI`, `NDBI`, `NDWI`, `MNDWI`, & klasifikasi tutupan lahan 4 kelas pada **Tab 01** (`src/satellite_pipeline.py`) |
| **Bab 11** | Landsat vs Sentinel-2, *Subsetting* & Komposit Kanal | *Subsetting* AOI Depok + *linear contrast stretch* 2–98% pada komposit `4-3-2`, `5-4-3`, `7-5-3` pada **Tab 01** (`src/satellite_pipeline.py`) |
| **Bab 12** | Pemantauan Iklim & Lingkungan | Ekstraksi LST Band 10 (`lwir11`), `SUHII`, pendinginan BGI, validasi Open-Meteo, & stabilitas 3 tanggal pada **Tab 02** (`src/satellite_pipeline.py`, `src/scientific_validation.py`) |
| **Bab 13** | DEM & Analisis Medan Digital | Copernicus DEM 30 m, *Slope*, *Aspect*, *Hillshade*, *Elevation Profile* vs LST, & *Viewshed 3D* pada **Tab 03** (`src/terrain_engine.py`) |
| **Bab 14** | Geovisualisasi 3D & WebGIS 3D | Peta Prisma 3D WebGL (PyDeck) + ekstrusi bangunan 3D OSM + *Vertical Exaggeration* + ekspor `.KMZ` pada **Tab 04** (`ui/map_3d.py`, `src/kmz_exporter.py`) |
| **Bab 15** | Masa Depan Geospasial (*Cloud* & *GeoAI*) | Planetary Computer STAC/TiTiler COG + Random & Spatial Block CV + **TreeSHAP** + Simulator Mitigasi BGI *real-time* pada **Tab 05** (`src/xai_model.py`, `src/scientific_validation.py`) |

---

## Hasil Kuantitatif Riil Terverifikasi

- **Citra Satelit Utama:** Landsat 9 `LC09_L2SP_122065_20260906_02_T1` (**2026-09-06**, awan AOI **0,00%**) + Sentinel-2C `S2C_MSIL2A_20260905T025521...` (**2026-09-05**, awan **0,06%**). Harmonisasi lintas sensor NDVI Sentinel-2C 10 m vs Landsat 9 30 m menghasilkan Pearson **$r = 0{,}9295$** dan Spearman **$\rho = 0{,}9030$**.
- **Suhu Permukaan (LST) & Konteks Meteorologi:** Rerata LST AOI **43,10 °C** (rentang **32,39–49,95 °C**, SUHII maks **+10,92 °C**); suhu udara 2 m Open-Meteo pukul 10:00 WIB = **31,9 °C** (RH **43%**, angin **1,7 km/jam**, radiasi surya **725 W/m²**).
- **Efek Pendinginan *Blue-Green Infrastructure* & Stabilitas 3 Tanggal:** Badan Air (**36,57 °C**, **−7,94 °C** vs urban) dan Vegetasi Rapat (**39,07 °C**, **−5,44 °C** vs urban) jauh lebih sejuk dibandingkan Lahan Terbuka/Campuran (**42,11 °C**) dan Kawasan Terbangun (**44,51 °C**). Pola ini konsisten pada 3 tanggal bebas awan 0,00% (`2026-08-29`, `2026-09-06`, `2026-10-16`) dengan korelasi pola spasial **$r = 0{,}9089\text{--}0{,}9582$**.
- **Analisis Medan & Viewshed:** Elevasi Copernicus DEM **41,93–107,43 m dpl** (slope maks **22,43°**); Menara Sensor IoT UI (tinggi 15 m, radius 2,2 km) menjangkau visibilitas langsung **7,223 km² (49,79%)**; transek UI ke Margonda hingga Ciliwung (**2,078 km**) merekam lonjakan suhu di punggungan Margonda (~45,2 °C) dan pendinginan tajam di lembah Ciliwung (~38,8 °C).
- **Explainable Machine Learning (TreeSHAP & Spatial Block CV):** Pada 5-Fold CV acak, Random Forest mengungguli OLS ($R^2 = 0{,}8614$ vs $0{,}6958$; RMSE $1{,}091\text{ °C}$ vs $1{,}617\text{ °C}$; MAE $0{,}821\text{ °C}$). Pada uji **Spatial Block 4-Kuadran CV** tanpa kebocoran spasial, Random Forest tetap unggul ($R^2 = 0{,}5358$, RMSE $1{,}715\text{ °C}$) atas XGBoost ($R^2 = 0{,}5267$) dan OLS ($R^2 = 0{,}5031$). Tiga pemicu terkuat TreeSHAP: **NDBI** ($1{,}1965\text{ °C}$, $r = +0{,}957$), **Jarak ke Vegetasi Rapat** ($0{,}7440\text{ °C}$, $r = +0{,}785$), dan **Jarak ke Badan Air** ($0{,}4544\text{ °C}$, $r = +0{,}826$).
- **Simulasi Mitigasi BGI:** Skenario Moderat (+15%) menurunkan rerata LST urban **−0,427 °C** (maks lokal **−4,57 °C**, hotspot $\ge 44\text{ °C}$ turun **−23,0%** dari 10.886 ke 8.378 sel); Skenario Ambisius (+30%) menurunkan rerata LST urban **−0,766 °C** (maks lokal **−5,44 °C**, hotspot $\ge 44\text{ °C}$ turun **−37,8%** dari 10.886 ke 6.769 sel).

| Panel Multispektral & LST (300 DPI) | Panel DEM, Viewshed & Profil (300 DPI) |
|---|---|
| ![Fig 01](data/figures/fig01_multispectral_lst_depok.png) | ![Fig 02](data/figures/fig02_terrain_viewshed_profile.png) |

| Efek Pendinginan BGI (300 DPI) | TreeSHAP & Simulasi Mitigasi BGI (300 DPI) |
|---|---|
| ![Fig 03](data/figures/fig03_bgi_cooling_analysis.png) | ![Fig 04](data/figures/fig04_xai_shap_and_simulation.png) |

---

## Modularisasi Struktur Path Folder & Penjelasan Berkas

Saya memisahkan kode program ke dalam **4 lapisan modular** (*Configuration*, *Domain/Geospatial Core*, *Presentation UI*, dan *Orchestration/Testing*) agar mudah dirawat, diuji secara terisolasi, dan direplikasi oleh peneliti lain.

### Pohon Direktori Proyek

```text
depok-thermal-3d-webgis/
├── .streamlit/
│   └── config.toml                # Konfigurasi tema terang profesional & perilaku server Streamlit
├── app.py                         # Entry point tipis aplikasi WebGIS (80 baris)
├── config.py                      # Single source of truth: AOI Depok, konstanta USGS C2 L2, & endpoint API
├── requirements.txt               # Daftar pustaka Python terverifikasi untuk eksekusi lokal
├── .gitignore                     # Pengecualian cache Python, virtual environment, & berkas sementara
├── src/                           # Lapisan komputasi & analitik geospasial (domain logic)
│   ├── __init__.py
│   ├── satellite_pipeline.py      # STAC/TiTiler COG Landsat 9, audit QA_PIXEL, Sentinel-2C 10 m, & Open-Meteo
│   ├── terrain_engine.py          # Copernicus DEM GLO-30, Slope, Aspect, Hillshade, Profil & Viewshed 3D
│   ├── urban_morphology.py        # Akuisisi 5.809 bangunan 3D OpenStreetMap & jarak Euclidean BGI
│   ├── xai_model.py               # Benchmark 5-Fold CV (OLS/RF/XGBoost), TreeSHAP, & simulator mitigasi BGI
│   ├── scientific_validation.py   # Validasi lintas sensor S2-L9, Spatial Block CV, & stabilitas 3 tanggal
│   ├── kmz_exporter.py            # Serializer Peta Prisma 3D UHI ke format .KMZ (Google Earth Pro)
│   └── figure_builder.py          # Generator 4 panel grafik publikasi ilmiah resolusi 300 DPI
├── ui/                            # Lapisan presentasi antarmuka WebGIS 3D (presentation logic)
│   ├── __init__.py
│   ├── styles.py                  # Stylesheet CSS kustom (tema slate-navy & kartu KPI tanpa emoji)
│   ├── data_loader.py             # Pemuat artefak GeoTIFF, CSV, GeoJSON, JSON, & model ML ter-cache
│   ├── map_3d.py                  # Builder PyDeck 3D WebGL (ColumnLayer prisma + GeoJsonLayer bangunan 3D)
│   └── tabs.py                    # Komponen sidebar, header KPI, dan 5 tab tematik Bab 9-15
├── scripts/
│   └── run_pipeline.py            # Orkestrator pipeline end-to-end dari akuisisi cloud hingga ekspor artefak
├── tests/
│   └── test_geospatial_core.py    # 6 unit test komputasi geospasial, indeks spektral, & integritas artefak
├── docs/
│   └── images/                    # Tangkapan layar verifikasi WebGIS 3D & bukti pencarian gap Scopus AI
└── data/
    ├── processed/                 # Keluaran raster GeoTIFF, tabel CSV, GeoJSON 3D, model .pkl, & metrik JSON
    ├── figures/                   # 4 panel figur analitik resolusi 300 DPI untuk makalah ilmiah
    └── exports/                   # Depok_UHI_3D_Prism.kmz (1.804 blok prisma 3D untuk Google Earth Pro)
```

### Penjelasan Lengkap Setiap Path Folder & Berkas

| Path Folder / Berkas | Lapisan | Peran & Tanggung Jawab Modular |
|---|---|---|
| `app.py` | Entry Point | Menjalankan aplikasi Streamlit, mengaktifkan tema dari `ui/styles.py`, memuat artefak ter-cache dari `ui/data_loader.py`, lalu menyusun 5 tab tematik Bab 9–15. |
| `config.py` | Konfigurasi | Menyimpan batas koordinat AOI Depok (`EPSG:4326` & `EPSG:32748`), koordinat 6 landmark (UI, Margonda, Ciliwung, dll.), konstanta kalibrasi USGS Collection 2 Level-2, serta URL STAC/TiTiler/Overpass/Open-Meteo. |
| `.streamlit/config.toml` | Konfigurasi UI | Mengatur palet tema dasar terang (*primary* `#0F4C81`, latar `#F8FAFC`, teks `#0F172A`) dan menonaktifkan telemetri penggunaan Streamlit. |
| `requirements.txt` | Dependensi | Mendefinisikan seluruh paket Python yang dibutuhkan (`streamlit`, `pydeck`, `plotly`, `rasterio`, `shapely`, `scikit-learn`, `xgboost`, `shap`, `pystac-client`, `planetary-computer`, dll.). |
| `src/satellite_pipeline.py` | Domain Core | Menarik potongan COG Landsat 9 (30 m + Band 10 termal) dan Sentinel-2C (10 m) lewat Planetary Computer STAC + TiTiler `/item/bbox`, mengaudit bitmask awan `QA_PIXEL` per AOI, menghitung LST/NDVI/NDBI/NDWI/MNDWI, dan menarik suhu udara Open-Meteo. |
| `src/terrain_engine.py` | Domain Core | Memproses Copernicus DEM GLO-30 (30 m) menjadi elevasi, *Slope*, *Aspect*, *Hillshade* (45°/315°), transek *Elevation Profile* vs LST, serta kalkulasi *Viewshed 3D* (*Line-of-Sight*) menara sensor IoT. |
| `src/urban_morphology.py` | Domain Core | Mengambil 5.809 poligon tapak bangunan OpenStreetMap via Overpass API, mengestimasi ketinggian 3D per bangunan, dan menghitung raster jarak Euclidean menuju ruang hijau (*Green*) dan badan air (*Blue*). |
| `src/xai_model.py` | Domain Core | Melatih dan membandingkan OLS, Random Forest, dan XGBoost dengan 5-Fold Cross-Validation, mengekstrak kontribusi fisik **TreeSHAP** (`°C`), serta menjalankan simulator *what-if* mitigasi BGI. |
| `src/scientific_validation.py` | Domain Core | Menjalankan tiga uji ketahanan ilmiah: harmonisasi lintas sensor Sentinel-2C vs Landsat 9, uji generalisasi **Spatial Block 4-Kuadran CV**, dan validasi stabilitas multi-temporal pada 3 tanggal bebas awan. |
| `src/kmz_exporter.py` | Domain Core | Mengonversi agregasi intensitas SUHII menjadi dokumen KML/KMZ terkompresi (`Depok_UHI_3D_Prism.kmz`, 1.804 blok prisma 3D) yang siap dieksplorasi secara luring di Google Earth Pro. |
| `src/figure_builder.py` | Domain Core | Menghasilkan 4 gambar panel multi-sumbu beresolusi 300 DPI di `data/figures/` untuk kebutuhan makalah ilmiah dan presentasi. |
| `ui/styles.py` | Presentation UI | Menyuntikkan CSS kustom bergaya dashboard ilmiah (sidebar slate-navy, kartu KPI berbatas tegas, header hero, tipografi bersih tanpa ikon emoji). |
| `ui/data_loader.py` | Presentation UI | Membaca raster GeoTIFF, dataset CSV, GeoJSON 5.809 bangunan, ringkasan JSON, hasil validasi ilmiah, dan model `.pkl` dengan `@st.cache_data` dan `@st.cache_resource`. |
| `ui/map_3d.py` | Presentation UI | Merakit scene peta 3D WebGL PyDeck (`ColumnLayer` prisma termal/pendinginan + `GeoJsonLayer` ekstrusi bangunan 3D OSM + basemap Carto Positron). |
| `ui/tabs.py` | Presentation UI | Merender panel samping provenans data, 5 kartu metrik KPI, dan 5 tab interaktif (`01.` Multispektral hingga `05.` XAI & Simulator BGI). |
| `scripts/run_pipeline.py` | Orkestrator | Menjalankan seluruh alur kerja *end-to-end* secara sekuensial dari penarikan data cloud hingga penyimpanan seluruh artefak ke `data/`. |
| `tests/test_geospatial_core.py` | Pengujian | Memvalidasi rumus indeks spektral, konversi termal, perhitungan *Slope/Hillshade/Viewshed*, keberadaan artefak riil, serta validitas arsip `.KMZ`. |
| `data/processed/` | Artefak Data | Menyimpan 10 layer raster `.tif`, 5 komposit citra `.png`, `depok_geospatial_dataset.csv`, `depok_buildings_3d.geojson`, `best_uhi_model.pkl`, `pipeline_summary.json`, dan `scientific_validation.json`. |
| `data/figures/` | Artefak Visual | Menyimpan 4 figur publikasi ilmiah 300 DPI (`fig01` hingga `fig04`). |
| `data/exports/` | Artefak 3D | Menyimpan berkas `Depok_UHI_3D_Prism.kmz` untuk dibuka pada perangkat lunak Google Earth Pro. |
| `docs/images/` | Dokumentasi | Menyimpan tangkapan layar aplikasi WebGIS 3D terbaru serta bukti penelusuran *research gap* Scopus AI. |

---

## Panduan Menjalankan di Lokal

Seluruh artefak hasil pengolahan data riil (`data/processed/`, `data/figures/`, dan `data/exports/`) sudah tersedia di repositori ini. Artinya, **Anda dapat langsung membuka WebGIS 3D tanpa harus menunggu proses penarikan citra satelit ulang**. Koneksi internet hanya dibutuhkan untuk menampilkan peta dasar Carto/PyDeck atau jika Anda ingin menjalankan ulang `scripts/run_pipeline.py`.

### Prasyarat Sistem
- **Python 3.10 atau lebih baru** (teruji pada Python 3.12 di Windows 11).
- **pip** (pengelola paket Python) dan **Git** (opsional, untuk clone repositori).
- **Google Earth Pro Desktop** (opsional, hanya jika ingin membuka berkas `data/exports/Depok_UHI_3D_Prism.kmz`).

---

### Opsi A — Menjalankan Langsung di Python Global (Paling Cepat)

Gunakan opsi ini jika paket sudah atau ingin diinstal langsung pada Python utama di laptop Anda tanpa membuat *virtual environment*:

```powershell
# 1. Clone repositori (lewati jika folder proyek sudah ada di komputer lokal)
git clone https://github.com/DHard4114/depok-thermal-3d-webgis.git
cd depok-thermal-3d-webgis

# 2. Instal dependensi (cukup dijalankan satu kali)
pip install -r requirements.txt

# 3. Jalankan aplikasi WebGIS 3D interaktif
streamlit run app.py
```

Setelah perintah di atas dijalankan, buka peramban (*browser*) dan akses **`http://localhost:8501`**.

---

### Opsi B — Menjalankan dengan Virtual Environment (`.venv`, *Best Practice*)

Gunakan opsi ini pada komputer baru atau lingkungan penelitian bersama agar versi pustaka tidak berbenturan dengan proyek Python lain.

**Windows (PowerShell):**
```powershell
git clone https://github.com/DHard4114/depok-thermal-3d-webgis.git
cd depok-thermal-3d-webgis

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```
> *Catatan PowerShell:* Jika muncul kendala *execution policy* saat mengaktifkan `.venv`, jalankan `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` satu kali lalu ulangi `.\.venv\Scripts\Activate.ps1`.

**Windows (Command Prompt / CMD):**
```cmd
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
streamlit run app.py
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

---

### Perintah Tambahan (Pengujian, Re-Run Pipeline, & Google Earth Pro)

```powershell
# 1. Menjalankan seluruh pengujian unit & pemeriksaan integritas artefak (6/6 OK)
python -m unittest discover -s tests -v

# 2. (Opsional) Menarik & mengolah ulang seluruh data satelit, DEM, OSM, model XAI, grafik, & KMZ dari cloud
python scripts/run_pipeline.py

# 3. (Opsional) Menjalankan ulang modul validasi ilmiah (S2-L9, Spatial Block CV, & 3 tanggal)
python -m src.scientific_validation

# 4. (Opsional) Menjalankan WebGIS pada port alternatif jika port 8501 sedang terpakai
streamlit run app.py --server.port 8502
```

**Membuka Peta Prisma 3D di Google Earth Pro:**
1. Buka aplikasi **Google Earth Pro** di komputer lokal.
2. Pilih menu `File` > `Open...`, lalu pilih berkas `data/exports/Depok_UHI_3D_Prism.kmz` (atau unduh langsung dari tombol pada **Tab 04** di WebGIS).
3. Putar sudut pandang (*tilt* dengan `Shift + Drag` atau klik tengah tetikus) untuk melihat elevasi 3D blok prisma intensitas SUHII di Koridor Margonda, Beji, dan Universitas Indonesia.

---

## Rujukan Ilmiah Terverifikasi (Scopus / Open-Access)

1. A. Mishra *et al.*, "Improving the Prediction of Land Surface Temperature Using Hyperparameter-Tuned Machine Learning Algorithms," *Atmosphere*, vol. 16, no. 11, 1295, 2025. DOI: `10.3390/atmos16111295`
2. J. Garzón Barrero *et al.*, "A Remote Sensing Approach for Surface Urban Heat Island Modeling in a Tropical Colombian City Using Regression Analysis and Machine Learning Algorithms," *Remote Sensing*, vol. 13, no. 21, 4256, 2021. DOI: `10.3390/rs13214256`
3. B. Bechtel, K. Zakšek, and G. A. Hoshyaripour, "Downscaling Land Surface Temperature in an Urban Area: A Case Study for Hamburg, Germany," *Remote Sensing*, vol. 4, no. 10, pp. 3184–3200, 2012. DOI: `10.3390/rs4103184`
4. C. Rodrigues de Almeida *et al.*, "Combination of Sentinel-2 and MODIS for Enhanced Thermal Data Resolution," *ISPRS Annals*, vol. X-G-2025, pp. 729–736, 2025. DOI: `10.5194/isprs-annals-x-g-2025-729-2025`
5. G. Berdou, S. Shrestha, and M. Hahn, "Integration of Sentinel-2 and Landsat-8 Data for Surface Reflectance Time-Series Analysis," *ISPRS Archives*, vol. XLII-4/W18, pp. 205–210, 2019. DOI: `10.5194/isprs-archives-xlii-4-w18-205-2019`
6. Pritipadmaja, R. D. Garg, and A. K. Sharma, "Assessing the Cooling Effect of Blue-Green Spaces: Implications for Urban Heat Island Mitigation," *Water*, vol. 15, no. 16, 2983, 2023. DOI: `10.3390/w15162983`
7. H. R. Shabrina *et al.*, "Analysis of the Correlation Between Urban Development and Population with the Urban Heat Island Phenomenon in South Jakarta City," *Advances in Social Science, Education and Humanities Research*, 2023. DOI: `10.2991/978-2-38476-066-4_6`
8. M. La Guardia, "3D Urban Digital Twinning on the Web with Low-Cost Technology: 3D Geospatial Data and IoT Integration for Wellness Monitoring," *Big Data and Cognitive Computing*, vol. 9, no. 4, 107, 2025. DOI: `10.3390/bdcc9040107`
9. Y. Ying *et al.*, "Toward 3D Property Valuation—A Review of Urban 3D Modelling Methods for Digital Twin Creation," *ISPRS IJGI*, vol. 12, no. 1, 2, 2022. DOI: `10.3390/ijgi12010002`
10. D. A. McCarty, J. Lee, and H. W. Kim, "Machine Learning Simulation of Land Cover Impact on Surface Urban Heat Island Surrounding Park Areas," *Sustainability*, vol. 13, no. 22, 12678, 2021. DOI: `10.3390/su132212678`
11. Y. Dou *et al.*, "Urban Land Extraction Using VIIRS Nighttime Light Data: An Evaluation of Three Popular Methods," *Remote Sensing*, vol. 9, no. 2, 175, 2017. DOI: `10.3390/rs9020175`
12. P. Reiners, J. A. Sobrino, and C. Kuenzer, "Satellite-Derived Land Surface Temperature Dynamics in the Context of Global Change—A Review," *Remote Sensing*, vol. 15, no. 7, 1857, 2023. DOI: `10.3390/rs15071857`
