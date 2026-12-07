# Depok Thermal-3D Cloud WebGIS

**Nama:** Daffa Hardhan  
**NPM:** 2306161763  
**Program Studi:** Teknik Komputer, Departemen Teknik Elektro, Fakultas Teknik Universitas Indonesia (FTUI)  
**Mata Kuliah:** Teknologi Geospasial — Tugas Pengganti UAS (TPUAS)  
**Repositori:** https://github.com/DHard4114/depok-thermal-3d-webgis

---

## Pratinjau Aplikasi WebGIS 3D Interaktif

| Geovisualisasi 3D Prisma UHI + Bangunan OSM (Tab 4) | Inspeksi Multispektral Sentinel-2 10 m & NDVI (Tab 1) |
|---|---|
| ![Depok Thermal-3D WebGIS Tab 4](docs/images/SS_WebGIS_3D_Tab4.png) | ![Depok Thermal-3D WebGIS Tab 1](docs/images/SS_WebGIS_Tab1_Multispectral.png) |

---

## Ringkasan Penelitian & Validasi *Research Gap* (Scopus AI)

Aplikasi **Depok Thermal-3D Cloud WebGIS** ini saya bangun berdasarkan identifikasi *research gap* nyata dari **Scopus AI** (akses institusional Universitas Indonesia) dan 12 publikasi jurnal Q1/Scopus terverifikasi terkait *Surface Urban Heat Island* (SUHI), *Land Surface Temperature* (LST), *Digital Elevation Model* (DEM), *3D WebGIS*, *Explainable Machine Learning*, dan *Blue-Green Infrastructure* (BGI) di kota tropis, dengan lokasi kajian **Koridor Margonda Raya — Beji — Universitas Indonesia — Lembah Sungai Ciliwung, Kota Depok** (`[106.8080, -6.3950, 106.8520, -6.3480]`, UTM 48S `EPSG:32748`).

### Matriks Keterlacakan Jujur terhadap *Gap* Scopus AI
Saya memisahkan secara transparan antara *gap* yang **terjawab penuh oleh implementasi sistem** dan *gap* yang **terjawab parsial (dicatat jujur sebagai limitasi & riset lanjutan)**:

| Gap / Tema Scopus AI | Status | Implementasi Nyata & Bukti Terverifikasi |
|---|---|---|
| **Integrasi Multi-Sensor (Landsat + Sentinel-2 + DEM + 3D WebGIS)** | **Terjawab Penuh** | Harmonisasi Landsat 9 C2 L2 (30 m + Termal Band 10), Sentinel-2C L2A (10 m), Copernicus DEM GLO-30 (30 m), dan 5.809 poligon bangunan 3D OSM ke satu grid metrik `EPSG:32748` (28.199 piksel valid). |
| **Kendala Tutupan Awan di Wilayah Tropis** | **Terjawab (Level Seleksi Citra)** | Audit bitmask USGS `QA_PIXEL` (CFMask) khusus di dalam batas AOI Depok sehingga memperoleh scene **Landsat 9 bebas awan 0,00% lokal** (`2026-09-06`) berpasangan selisih 1 hari dengan **Sentinel-2C awan 0,06%** (`2026-09-05`). |
| **Pemanfaatan DEM & Morfologi Vertikal 3D** | **Terjawab Penuh** | Perhitungan *Slope*, *Aspect*, *Hillshade* (45°/315°), transek *Elevation Profile* vs LST (UI → Margonda → Ciliwung), *Viewshed 3D* menara sensor IoT, serta ekstraksi tinggi 3D bangunan OSM sebagai fitur model. |
| **Visualisasi 3D WebGIS & Dukungan Kebijakan (*Scenario Analysis*)** | **Terjawab Penuh** | Peta Prisma 3D WebGL interaktif (PyDeck) + ekstrusi bangunan 3D OSM + kontrol *Vertical Exaggeration* & *Pitch* + ekspor `Depok_UHI_3D_Prism.kmz` (1.804 blok prisma untuk Google Earth Pro) + simulator *what-if* BGI. |
| **Analitik Lanjutan (*Explainable AI*) & Pendinginan Sinergis BGI** *(Emerging Themes)* | **Terjawab Penuh** | Benchmark 5-Fold CV (OLS $R^2=0{,}6958$ vs Random Forest $R^2=0{,}8614$, RMSE $1{,}091\text{ °C}$, MAE $0{,}821\text{ °C}$), interpretasi fisik **TreeSHAP**, dan kuantifikasi mitigasi BGI. |
| **Aksesibilitas & Pemrosesan Data Skala Besar** | **Terjawab Penuh** | Arsitektur *Cloud-Native Geospatial* menggunakan Planetary Computer STAC + TiTiler `/item/bbox` (*server-side COG cropping* tanpa mengunduh scene bergigabyte). |
| **Validasi Lapangan (*In-Situ Ground Sensors*)** | **Parsial *(Limitasi Jujur)*** | Belum memasang jaringan termometer fisik di lapangan; divalidasi dengan data meteorologi historis **Open-Meteo Archive** tepat jam lintasan satelit 10:00 WIB (31,9 °C, RH 43%, radiasi 725 W/m²) dan dilengkapi *Viewshed 3D* untuk perencanaan lokasi menara sensor IoT masa depan. |
| **Dinamika Multi-Musim & UHI Malam (*Nighttime LST*)** | **Parsial *(Limitasi Jujur)*** | Menggunakan pasangan *near-synchronous* siang hari musim kemarau; analisis deret waktu lintas musim dan LST malam (ECOSTRESS/MODIS) menjadi arah pengembangan lanjutan. |

---

## Cakupan Lengkap Materi Pasca-UTS (Shellito Bab 9–15)

| Bab | Topik Buku Shellito | Implementasi Modul & Tab WebGIS |
|---|---|---|
| **Bab 9** | Citra Resolusi Tinggi & Interpretasi Visual | Sentinel-2C 10 m (*Natural Color* & *CIR*) + 5.809 tapak bangunan OSM → **Tab 1** (`src/satellite_pipeline.py`, `src/urban_morphology.py`) |
| **Bab 10** | Spektrum EM, Indeks Spektral & Klasifikasi | Kalibrasi reflektansi USGS C2 L2, `NDVI`, `NDBI`, `NDWI`, `MNDWI`, & klasifikasi tutupan lahan 4 kelas → **Tab 1** (`src/satellite_pipeline.py`) |
| **Bab 11** | Landsat vs Sentinel-2, *Subsetting* & Komposit Kanal | *Subsetting* AOI Depok + *linear contrast stretch* 2–98% pada komposit `4-3-2`, `5-4-3`, `7-5-3` → **Tab 1** (`src/satellite_pipeline.py`) |
| **Bab 12** | Pemantauan Iklim & Lingkungan | Ekstraksi LST Band 10 (`lwir11`), `SUHII`, kurva peluruhan pendinginan BGI, & validasi Open-Meteo → **Tab 2** (`src/satellite_pipeline.py`, `src/urban_morphology.py`) |
| **Bab 13** | DEM & Analisis Medan Digital | Copernicus DEM 30 m, *Slope*, *Aspect*, *Hillshade*, *Elevation Profile* vs LST, & *Viewshed 3D* → **Tab 3** (`src/terrain_engine.py`) |
| **Bab 14** | Geovisualisasi 3D & WebGIS 3D | Peta Prisma 3D WebGL (PyDeck) + ekstrusi bangunan 3D OSM + *Vertical Exaggeration* + ekspor `.KMZ` → **Tab 4** (`ui/map_3d.py`, `src/kmz_exporter.py`) |
| **Bab 15** | Masa Depan Geospasial (*Cloud* & *GeoAI*) | Planetary Computer STAC/TiTiler COG + 5-Fold CV + **TreeSHAP** + Simulator Mitigasi BGI *real-time* → **Tab 5** (`src/xai_model.py`) |

---

## Hasil Kuantitatif Riil Terverifikasi (`data/processed/pipeline_summary.json`)

- **Citra Satelit:** Landsat 9 `LC09_L2SP_122065_20260906_02_T1` (**2026-09-06**, awan AOI **0,00%**) + Sentinel-2C `S2C_MSIL2A_20260905T025521...` (**2026-09-05**, awan **0,06%**).
- **Suhu Permukaan (LST) & Konteks Meteorologi:** Rerata LST AOI **43,10 °C** (rentang **32,39–49,95 °C**, SUHII maks **+10,92 °C**); suhu udara 2 m Open-Meteo pukul 10:00 WIB = **31,9 °C** (RH **43%**, angin **1,7 km/jam**, radiasi surya **725 W/m²**).
- **Efek Pendinginan *Blue-Green Infrastructure*:** Badan Air (**36,57 °C**, **−7,94 °C** vs urban) dan Vegetasi Rapat (**39,07 °C**, **−5,44 °C** vs urban) jauh lebih sejuk dibandingkan Lahan Terbuka/Campuran (**42,11 °C**) dan Kawasan Terbangun (**44,51 °C**).
- **Analisis Medan & Viewshed:** Elevasi Copernicus DEM **41,93–107,43 m dpl** (slope maks **22,43°**); Menara Sensor IoT UI (tinggi 15 m, radius 2,2 km) menjangkau visibilitas langsung **7,223 km² (49,79%)**; transek UI → Margonda → Ciliwung (**2,078 km**) merekam lonjakan suhu di punggungan Margonda (~45,2 °C) dan pendinginan tajam di lembah Ciliwung (~38,8 °C).
- **Explainable Machine Learning (TreeSHAP):** Random Forest mengungguli OLS ($R^2 = 0{,}8614$ vs $0{,}6958$; RMSE $1{,}091\text{ °C}$ vs $1{,}617\text{ °C}$; MAE $0{,}821\text{ °C}$). Tiga pemicu terkuat: **NDBI** ($1{,}1965\text{ °C}$, $r=+0{,}957$), **Jarak ke Vegetasi Rapat** ($0{,}7440\text{ °C}$, $r=+0{,}785$), dan **Jarak ke Badan Air** ($0{,}4544\text{ °C}$, $r=+0{,}826$).
- **Simulasi Mitigasi BGI:** Skenario Moderat (+15%) menurunkan rerata LST urban **−0,427 °C** (maks lokal **−4,57 °C**, hotspot $\ge 44\text{ °C}$ turun **−23,0%** dari 10.886 → 8.378 sel); Skenario Ambisius (+30%) menurunkan rerata LST urban **−0,766 °C** (maks lokal **−5,44 °C**, hotspot $\ge 44\text{ °C}$ turun **−37,8%** dari 10.886 → 6.769 sel).

| Panel Multispektral & LST (300 DPI) | Panel DEM, Viewshed & Profil (300 DPI) |
|---|---|
| ![Fig 01](data/figures/fig01_multispectral_lst_depok.png) | ![Fig 02](data/figures/fig02_terrain_viewshed_profile.png) |

| Efek Pendinginan BGI (300 DPI) | TreeSHAP & Simulasi Mitigasi BGI (300 DPI) |
|---|---|
| ![Fig 03](data/figures/fig03_bgi_cooling_analysis.png) | ![Fig 04](data/figures/fig04_xai_shap_and_simulation.png) |

---

## Arsitektur Modular Proyek

```text
depok-thermal-3d-webgis/
├── app.py                         # Entry point tipis Streamlit (74 baris)
├── config.py                      # Single source of truth: AOI Depok, konstanta USGS C2 L2, & endpoint cloud
├── requirements.txt               # Dependensi Python minimal
├── .gitignore                     # Pengecualian cache Python & berkas sementara
├── src/                           # Lapisan komputasi & analitik geospasial (domain logic)
│   ├── __init__.py
│   ├── satellite_pipeline.py      # STAC/TiTiler COG Landsat 9, audit QA_PIXEL, Sentinel-2 10 m, & Open-Meteo
│   ├── terrain_engine.py          # Copernicus DEM 30 m, Slope, Aspect, Hillshade, Profil & Viewshed 3D
│   ├── urban_morphology.py        # Akuisisi 5.809 bangunan 3D OpenStreetMap & jarak Euclidean BGI
│   ├── xai_model.py               # Benchmark 5-Fold CV (OLS/RF/XGBoost), TreeSHAP, & simulator mitigasi BGI
│   ├── kmz_exporter.py            # Serializer 3D Prism Map UHI ke format .KMZ (Google Earth Pro)
│   └── figure_builder.py          # Generator 4 panel grafik publikasi ilmiah 300 DPI
├── ui/                            # Lapisan presentasi WebGIS 3D (presentation logic)
│   ├── __init__.py
│   ├── data_loader.py             # Pemuat artefak raster, tabel, GeoJSON & model ML ter-cache
│   ├── map_3d.py                  # Builder PyDeck 3D WebGL (ColumnLayer prisma + GeoJsonLayer bangunan 3D)
│   └── tabs.py                    # Komponen sidebar, KPI header, dan 5 tab tematik Bab 9–15
├── scripts/
│   └── run_pipeline.py            # Orkestrator pipeline end-to-end dari akuisisi hingga ekspor
├── tests/
│   └── test_geospatial_core.py    # 5 unit test komputasi geospasial & integritas artefak riil
├── docs/images/                   # Bukti tangkapan layar WebGIS 3D & penelusuran Scopus AI
└── data/
    ├── processed/                 # Raster GeoTIFF, dataset CSV, GeoJSON 3D, model .pkl & metrik JSON
    ├── figures/                   # 4 grafik hasil analisis resolusi 300 DPI
    └── exports/                   # Depok_UHI_3D_Prism.kmz siap buka di Google Earth Pro
```

---

## Cara Instalasi, Pengujian & Menjalankan Program

```bash
# 1. Clone repositori & masuk ke folder proyek
git clone https://github.com/DHard4114/depok-thermal-3d-webgis.git
cd depok-thermal-3d-webgis

# 2. Instal dependensi Python (Python 3.10+)
pip install -r requirements.txt

# 3. Jalankan pengujian unit & integritas artefak (5/5 OK)
python -m unittest discover -s tests -v

# 4. (Opsional) Tarik & olah ulang seluruh data satelit/DEM/OSM riil dari awal
python scripts/run_pipeline.py

# 5. Jalankan aplikasi WebGIS 3D interaktif pada http://localhost:8501
streamlit run app.py
```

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
