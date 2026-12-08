"""
Nama          : Daffa Hardhan
NPM           : 2306161763
Program Studi : Teknik Komputer, Departemen Teknik Elektro, FTUI
Mata Kuliah   : Teknologi Geospasial — Tugas Pengganti UAS (TPUAS)
Modul         : Pengaturan Gaya Visual & Tipografi WebGIS (ui/styles.py)

Modul ini saya buat secara terpisah untuk mengatur estetika antarmuka WebGIS
agar tampil bersih, elegan, dan profesional bergaya dashboard ilmiah modern
tanpa menggunakan ikon emoji yang mengurangi kesan akademis.
"""

from __future__ import annotations

import streamlit as st

CUSTOM_CSS = """
<style>
  /* Ruang atas aman dari header Streamlit agar hero banner tidak terpotong */
  header[data-testid="stHeader"] {
    background: rgba(248, 250, 252, 0.9);
    backdrop-filter: blur(6px);
  }
  .block-container {
    padding-top: 3.1rem;
    padding-bottom: 2.2rem;
    padding-left: 1.85rem;
    padding-right: 1.85rem;
    max-width: 1400px;
  }

  /* Sidebar slate-navy rapi berbatas tegas */
  section[data-testid="stSidebar"] {
    background-color: #0F172A;
    color: #E2E8F0;
    border-right: 1px solid #1E293B;
  }
  section[data-testid="stSidebar"] * {
    color: #E2E8F0;
  }
  .sidebar-brand {
    padding-bottom: 0.7rem;
    border-bottom: 1px solid #1E293B;
    margin-bottom: 0.9rem;
  }
  .sidebar-brand-title {
    font-size: 1.15rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #FFFFFF !important;
    margin: 0;
  }
  .sidebar-brand-sub {
    font-size: 0.78rem;
    color: #94A3B8 !important;
    margin-top: 0.25rem;
    line-height: 1.4;
  }
  .sidebar-card {
    background: #1E293B;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 0.8rem 0.9rem;
    margin-bottom: 0.85rem;
    font-size: 0.81rem;
    line-height: 1.5;
  }
  .sidebar-card-label {
    font-size: 0.67rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #38BDF8 !important;
    font-weight: 600;
    margin-bottom: 0.42rem;
  }
  .sidebar-kv {
    display: flex;
    justify-content: space-between;
    gap: 0.5rem;
    padding: 0.19rem 0;
    border-bottom: 1px solid rgba(148, 163, 184, 0.14);
  }
  .sidebar-kv:last-child {
    border-bottom: none;
  }
  .sidebar-k {
    color: #94A3B8 !important;
  }
  .sidebar-v {
    color: #F8FAFC !important;
    font-weight: 500;
    text-align: right;
  }

  /* Header utama bergaya publikasi ilmiah */
  .hero-header {
    background: linear-gradient(135deg, #0F172A 0%, #0F4C81 100%);
    color: #FFFFFF;
    border-radius: 10px;
    padding: 1.15rem 1.45rem;
    margin-bottom: 0.95rem;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.08);
  }
  .hero-eyebrow {
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.1em;
    color: #BAE6FD;
    font-weight: 600;
    margin-bottom: 0.22rem;
  }
  .hero-title {
    font-size: 1.55rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    margin: 0 0 0.28rem 0;
    color: #FFFFFF;
    line-height: 1.2;
  }
  .hero-desc {
    font-size: 0.86rem;
    color: #E2E8F0;
    margin: 0;
    line-height: 1.42;
  }
  .hero-badges {
    display: flex;
    flex-wrap: wrap;
    gap: 0.42rem;
    margin-top: 0.65rem;
  }
  .hero-badge {
    background: rgba(255, 255, 255, 0.12);
    border: 1px solid rgba(255, 255, 255, 0.22);
    color: #F8FAFC;
    font-size: 0.71rem;
    font-weight: 500;
    padding: 0.16rem 0.58rem;
    border-radius: 999px;
  }

  /* Grid 5 kartu KPI seragam tinggi tanpa pemotongan teks */
  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 0.7rem;
    margin-bottom: 0.95rem;
  }
  @media (max-width: 1050px) {
    .kpi-grid {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
  }
  .kpi-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-top: 3px solid #0F4C81;
    border-radius: 8px;
    padding: 0.75rem 0.85rem;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    min-height: 98px;
  }
  .kpi-label {
    font-size: 0.68rem;
    font-weight: 700;
    color: #475569;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    line-height: 1.25;
  }
  .kpi-value {
    font-size: 1.38rem;
    font-weight: 700;
    color: #0F172A;
    letter-spacing: -0.02em;
    margin: 0.22rem 0 0.28rem 0;
    line-height: 1.15;
  }
  .kpi-sub {
    display: inline-block;
    width: fit-content;
    font-size: 0.7rem;
    font-weight: 600;
    padding: 0.14rem 0.48rem;
    border-radius: 999px;
    line-height: 1.25;
  }
  .kpi-sub-neutral {
    background: #F1F5F9;
    color: #334155;
  }
  .kpi-sub-hot {
    background: #FEF2F2;
    color: #B91C1C;
  }
  .kpi-sub-cool {
    background: #F0FDF4;
    color: #15803D;
  }
  .kpi-sub-accent {
    background: #EFF6FF;
    color: #0F4C81;
  }

  /* Kartu metrik sekunder (simulator Tab 05) */
  div[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-top: 3px solid #0F4C81;
    border-radius: 8px;
    padding: 0.75rem 0.9rem;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
  }
  div[data-testid="stMetricLabel"] {
    font-size: 0.73rem;
    font-weight: 600;
    color: #475569;
    text-transform: uppercase;
    letter-spacing: 0.03em;
  }
  div[data-testid="stMetricValue"] {
    font-size: 1.35rem;
    font-weight: 700;
    color: #0F172A;
  }

  /* Navigasi Tab elegan — seluruh 5 tab muat dalam satu baris */
  div[data-baseweb="tab-list"] {
    gap: 0.35rem;
    border-bottom: 1px solid #CBD5E1;
  }
  button[data-baseweb="tab"] {
    font-size: 0.82rem;
    font-weight: 600;
    color: #475569;
    padding: 0.52rem 0.75rem;
    white-space: nowrap;
  }
  button[data-baseweb="tab"][aria-selected="true"] {
    color: #0F4C81;
  }

  /* Subheader bagian dalam tab */
  .section-kicker {
    font-size: 0.7rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.09em;
    color: #0F4C81;
    margin-top: 0.25rem;
    margin-bottom: 0.1rem;
  }
  .section-heading {
    font-size: 1.12rem;
    font-weight: 700;
    color: #0F172A;
    margin: 0 0 0.75rem 0;
  }

  /* Kotak legenda warna & keterangan sensor (bebas emoji) */
  .legend-box {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-left: 3px solid #0F4C81;
    border-radius: 8px;
    padding: 0.62rem 0.85rem;
    margin-top: 0.45rem;
    margin-bottom: 0.65rem;
  }
  .legend-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 0.5rem;
    margin-bottom: 0.42rem;
    flex-wrap: wrap;
  }
  .legend-title {
    font-size: 0.68rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: #334155;
  }
  .sensor-tag {
    font-size: 0.68rem;
    font-weight: 600;
    color: #0F4C81;
    background: #EFF6FF;
    border: 1px solid #BFDBFE;
    padding: 0.1rem 0.48rem;
    border-radius: 999px;
  }
  .sensor-tag-thermal {
    color: #B91C1C;
    background: #FEF2F2;
    border-color: #FECACA;
  }
  .legend-items {
    display: flex;
    flex-wrap: wrap;
    gap: 0.42rem 0.75rem;
    align-items: center;
  }
  .legend-item {
    display: inline-flex;
    align-items: center;
    gap: 0.38rem;
    font-size: 0.76rem;
    color: #1E293B;
    line-height: 1.3;
  }
  .legend-swatch {
    width: 11px;
    height: 11px;
    border-radius: 3px;
    display: inline-block;
    flex-shrink: 0;
    border: 1px solid rgba(15, 23, 42, 0.2);
  }
  .legend-note {
    font-size: 0.75rem;
    color: #475569;
    margin-top: 0.42rem;
    line-height: 1.4;
  }

  /* Strip statistik dinamis mengikuti layer aktif */
  .stat-strip {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 0.5rem;
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    padding: 0.5rem 0.75rem;
    margin-top: 0.4rem;
    margin-bottom: 0.45rem;
  }
  .stat-cell-k {
    font-size: 0.66rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #64748B;
  }
  .stat-cell-v {
    font-size: 0.92rem;
    font-weight: 700;
    color: #0F172A;
  }
</style>
"""


def apply_custom_theme() -> None:
    """
    Saya menyuntikkan stylesheet CSS kustom ke halaman Streamlit untuk membangun
    tampilan dashboard geospasial yang bersih, kontras, dan bebas emoji.
    """
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
