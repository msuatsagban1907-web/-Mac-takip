import base64
import os
from datetime import date, datetime, timedelta
import streamlit as st
from config import LIGLER, favorileri_kaydet, favorileri_yukle
from api.espn import (
    coklu_siralama_haritasi_getir,
    eleme_turlarini_getir,
    espn_arama_yap,
    gunun_maclarini_getir,
    lig_puan_durumu_getir,
    mac_detaylarini_getir,
)
from ui.f1 import f1_sekmesini_ciz
from ui.futbol import mac_karti_ciz, mac_satiri_html, puan_tablosu_ciz, takim_profilini_ciz

st.set_page_config(page_title="Maç & F1 Takip", page_icon="⚽", layout="centered")

# --- CSS YÜKLE ---
if os.path.exists("style.css"):
    with open("style.css", "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

/* Üst Başlık ve Sağ Üst Büyüteç */
.ust-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 10px;
}
.ust-bosluk {
    width: 34px;
}
.uygulama-baslik {
    font-size: 19px;
    font-weight: 700;
    letter-spacing: 0.6px;
    color: #ffffff;
    text-align: center;
    margin: 0;
}
a.ara-ikon {
    width: 34px;
    height: 34px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: rgba(255, 255, 255, 0.08);
    border: 1px solid rgba(255, 255, 255, 0.16);
    border-radius: 10px;
    text-decoration: none !important;
    font-size: 16px;
}

/* Yatay Tarih Çubuğu */
.tarih-cubugu {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 5px;
    background: rgba(20, 26, 40, 0.75);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 12px;
    padding: 5px;
    margin-bottom: 12px;
}
a.tarih-kutu {
    flex: 1;
    text-align: center;
    text-decoration: none !important;
    padding: 6px 2px;
    border-radius: 8px;
    color: #9ca3af !important;
    font-size: 11px;
    line-height: 1.25;
}
a.tarih-kutu b {
    display: block;
    font-size: 14px;
    color: #ffffff;
}
a.tarih-kutu.aktif {
    background: rgba(255, 75, 75, 0.22);
    border: 1px solid rgba(255, 75, 75, 0.55);
    color: #ffffff !important;
}

# --- AÇILIŞ EKRANI ---
if "acilis_gosterildi" not in st.session_state:
    st.session_state["acilis_gosterildi"] = True
    logo_yolu, mime = None, None
    for dosya, tip in [("logo.jpg", "image/jpeg"), ("logo.png", "image/png"), ("logo.png.jpg", "image/jpeg")]:
        if os.path.exists(dosya):
            logo_yolu, mime = dosya, tip
            break
    if logo_yolu:
        with open(logo_yolu, "rb") as f:
            logo_b64 = base64.b64encode(f.read()).decode()
        st.markdown(
            f"""
            <style>
                @keyframes nefes {{ 0%, 100% {{ transform: scale(1); }} 50% {{ transform: scale(1.06); }} }}
                @keyframes kapat {{ 0% {{ opacity: 1; visibility: visible; }} 100% {{ opacity: 0; visibility: hidden; pointer-events: none; }} }}
                .splash-ekran {{ position: fixed; inset: 0; z-index: 999999; background-color: #0b0f19; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 16px; animation: kapat 0.4s ease 1.5s forwards; }}
                .splash-ekran img {{ width: 120px; height: 120px; border-radius: 26px; animation: nefes 1.2s ease-in-out infinite; box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5); }}
                .splash-ekran span {{ color: #ffffff; font-size: 18px; font-weight: 600; letter-spacing: 0.5px; }}
            </style>
            <div class="splash-ekran"><img src="data:{mime};base64,{logo_b64}"><span>Maç & F1 Takip</span></div>
            """,
            unsafe_allow_html=True,
        )

# --- STATE BAŞLATMA ---
st.session_state.setdefault("favoriler", favorileri_yukle())
st.session_state.setdefault("secilen_tarih", date.today())
st.session_state.setdefault("arama_acik", False)
st.session_state.setdefault("secilen_takim", None)
favoriler = st.session_state["favoriler"]

# --- ÜST BAŞLIK & ARAMA ---
baslik_col, ara_col = st.columns([5, 1])
with baslik_col:
    st.markdown("<h1 style='margin:0; font-size:26px;'>🏆 Maç & F1 Takip</h1>", unsafe_allow_html=True)
with ara_col:
    if st.button("🔍", key="arama_toggle", use_container_width=True, help="Takım veya Oyuncu Ara"):
        st.session_state["arama_acik"] = not st.session_state["arama_acik"]
        if not st.session_state["arama_acik"]:
            st.session_state["secilen_takim"] = None
        st.rerun()

if st.session_state["secilen_takim"]:
    takim_profilini_ciz(st.session_state["secilen_takim"], favoriler["futbol"])
    st.stop()

if st.session_state["arama_acik"]:
    with st.container(border=True):
        sorgu = st.text_input("Takım veya oyuncu ara", placeholder="Örn: Fenerbahçe, Barcelona, Arda Güler...", label_visibility="collapsed")
        if sorgu and len(sorgu.strip()) >= 2:
            takim_sonuc, oyuncu_sonuc = espn_arama_yap(sorgu.strip())
            if not takim_sonuc and not oyuncu_sonuc:
                st.caption("Sonuç bulunamadı.")
            else:
                if takim_sonuc:
                    st.caption("⚽ Takımlar")
                    for t in takim_sonuc[:6]:
                        if st.button(f"🛡️ {t['ad']} ({t['alt']})" if t["alt"] else f"🛡️ {t['ad']}", key=f"ara_t_{t['id']}", use_container_width=True):
                            st.session_state["secilen_takim"] = t
                            st.rerun()
                if oyuncu_sonuc:
                    st.caption("👤 Oyuncular")
                    for o in oyuncu_sonuc[:6]:
                        foto_h = f"<img src='{o['foto']}' width='24' height='24' style='border-radius:50%; object-fit:cover; vertical-align:middle; margin-right:6px;'>" if o["foto"] else "👤 "
                        st.markdown(f"<div style='padding:5px 8px; margin:3px 0; background:rgba(255,255,255,0.05); border-radius:7px; font-size:12.5px;'>{foto_h}<b>{o['ad']}</b> <span style='opacity:0.7;'>— {o['alt']}</span></div>", unsafe_allow_html=True)

# --- TARİH SEÇİCİ ---
t_col1, t_col2, t_col3 = st.columns([1, 3, 1])
with t_col1:
    if st.button("◀", use_container_width=True, help="Önceki Gün"):
        st.session_state["secilen_tarih"] -= timedelta(days=1)
        st.rerun()
with t_col2:
    yeni_tarih = st.date_input("Tarih", value=st.session_state["secilen_tarih"], label_visibility="collapsed")
    if yeni_tarih != st.session_state["secilen_tarih"]:
        st.session_state["secilen_tarih"] = yeni_tarih
        st.rerun()
with t_col3:
    if st.button("▶", use_container_width=True, help="Sonraki Gün"):
        st.session_state["secilen_tarih"] += timedelta(days=1)
        st.rerun()

secilen_tarih = st.session_state["secilen_tarih"]
tarih_iso = secilen_tarih.strftime("%Y-%m-%d")
sezon = secilen_tarih.year if secilen_tarih.month >= 7 else secilen_tarih.year - 1

with st.sidebar:
    st.header("Filtreler")
    secilen_ligler = st.multiselect("Futbol Ligleri", list(LIGLER.keys()), default=list(LIGLER.keys()))

ana_tab1, ana_tab2 = st.tabs(["⚽ Futbol", "🏎️ Formula 1"])

# ==================== FUTBOL SEKMESİ ====================
with ana_tab1:
    f_tab1, f_tab2, f_tab3 = st.tabs(["📅 Maçlar", "🏆 Puan Durumu", "⚔️ Eleme Turları"])
    with f_tab1:
        if st.button("🔄 Skorları Yenile", use_container_width=True):
            gunun_maclarini_getir.clear()
            mac_detaylarini_getir.clear()
            st.rerun()

        maclar, hata = gunun_maclarini_getir(secilen_tarih.strftime("%Y%m%d"))
        if hata:
            st.error(f"Hata: {hata}")
        else:
            gunun_maclari = [m for m in maclar if m["lig"] in secilen_ligler]
            siralama_map = coklu_siralama_haritasi_getir(tuple(sorted({m["lig"] for m in gunun_maclari})))

            with st.sidebar:
                st.divider()
                st.header("⭐ Favori Futbol Takımları")
                gunun_takimlari = sorted({m["ev"] for m in maclar} | {m["deplasman"] for m in maclar} | set(favoriler["futbol"]))
                yeni_futbol_fav = st.multiselect("Üstte sabitlenecek takımlar:", options=gunun_takimlari, default=favoriler["futbol"])
                if yeni_futbol_fav != favoriler["futbol"]:
                    favoriler["futbol"] = yeni_futbol_fav
                    favorileri_kaydet(favoriler)
                    st.rerun()

            if not gunun_maclari:
                st.info("Bu tarih ve lig filtresi için futbol maçı bulunamadı.")
            else:
                favori_maclar = [m for m in gunun_maclari if m["ev"] in favoriler["futbol"] or m["deplasman"] in favoriler["futbol"]]
                kalan = [m for m in gunun_maclari if m not in favori_maclar]
                canli_maclar = [m for m in kalan if m.get("durum") == "live"]
                diger_maclar = [m for m in kalan if m.get("durum") != "live"]

                if favori_maclar:
                    st.subheader("⭐ Favori Maçlarım")
                    for mac in favori_maclar:
                        st.caption(mac["lig"])
                        mac_karti_ciz(mac, favoriler["futbol"], siralama_map, tarih_iso)
                    st.divider()

                if canli_maclar:
                    st.subheader("🔴 Canlı Maçlar")
                    for mac in canli_maclar:
                        st.caption(mac["lig"])
                        mac_karti_ciz(mac, favoriler["futbol"], siralama_map, tarih_iso)
                    st.divider()

                for lig in secilen_ligler:
                    lig_maclari = [m for m in diger_maclar if m["lig"] == lig]
                    if lig_maclari:
                        st.subheader(lig)
                        for mac in lig_maclari:
                            mac_karti_ciz(mac, favoriler["futbol"], siralama_map, tarih_iso)

    with f_tab2:
        secilen_puan_ligi = st.selectbox("Lig Seç", list(LIGLER.keys()))
        slug = LIGLER[secilen_puan_ligi]
        puan_listesi, p_hata = lig_puan_durumu_getir(slug)
        if p_hata:
            st.error(p_hata)
        elif not puan_listesi:
            st.info("Bu lig için puan durumu bulunamadı.")
        else:
            puan_tablosu_ciz(puan_listesi, slug, favoriler["futbol"])

    with f_tab3:
        secilen_kupa = st.selectbox("Turnuva Seç", ["Şampiyonlar Ligi", "Avrupa Ligi"])
        turlar, e_hata = eleme_turlarini_getir(LIGLER[secilen_kupa], sezon)
        if e_hata:
            st.error(e_hata)
        elif not turlar:
            st.info(f"{secilen_kupa} {sezon}-{sezon + 1} eleme turları henüz başlamadı veya eşleşmeler belirlenmedi.")
        else:
            for tur_adi, tur_maclari in turlar.items():
                st.subheader(tur_adi)
                for m in tur_maclari:
                    with st.container(border=True):
                        st.markdown(mac_satiri_html(m["ev"], m["ev_logo"], m["deplasman"], m["dep_logo"], m["skor"], m["zaman"], favoriler["futbol"], durum=m.get("durum", "pre"), tarih_iso=tarih_iso), unsafe_allow_html=True)

# ==================== FORMULA 1 SEKMESİ ====================
with ana_tab2:
    f1_sekmesini_ciz(secilen_tarih, favoriler)
