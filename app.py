import base64
import os
from datetime import date, datetime, timedelta
import streamlit as st
from config import LIGLER, favorileri_kaydet, favorileri_yukle
from api.espn import (
    coklu_siralama_haritasi_getir,
    eleme_turlarini_getir,
    gunun_maclarini_getir,
    lig_puan_durumu_getir,
    tum_takimlari_getir,
)
from ui.f1 import f1_sekmesini_ciz
from ui.futbol import mac_karti_ciz, mac_satiri_html, puan_tablosu_ciz, takim_profilini_ciz

st.set_page_config(page_title="Saha & Pist", page_icon="⚡", layout="centered")

# --- CSS YÜKLE ---
if os.path.exists("style.css"):
    with open("style.css", "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# --- URL'DEN PROFİL VE TARİH OKU ---
if "profil_adi" not in st.session_state:
    st.session_state["profil_adi"] = st.query_params.get("u", "").strip().lower()

if "t" in st.query_params:
    st.session_state["acilis_gosterildi"] = True
    try:
        st.session_state["secilen_tarih"] = datetime.strptime(st.query_params["t"], "%Y-%m-%d").date()
    except Exception:
        pass
    del st.query_params["t"]
    st.rerun()

# --- STATE BAŞLATMA & GITHUB'A KAYDETME ---
if "favoriler" not in st.session_state:
    st.session_state["favoriler"] = favorileri_yukle(st.session_state["profil_adi"])

if st.session_state.pop("_fav_kaydet", False):
    favorileri_kaydet(st.session_state["favoriler"], st.session_state["profil_adi"])

st.session_state.setdefault("secilen_tarih", date.today())
st.session_state.setdefault("arama_acik", False)
st.session_state.setdefault("secilen_takim", None)

# --- AÇILIŞ EKRANI ---
if "acilis_gosterildi" not in st.session_state:
    st.session_state["acilis_gosterildi"] = True
    logo_yolu, mime = None, None
    for dosya, tip in [
        ("logo.png .JPG", "image/jpeg"),
        ("logo.jpg", "image/jpeg"),
        ("logo.png", "image/png"),
        ("logo.png.jpg", "image/jpeg"),
    ]:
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
            <div class="splash-ekran"><img src="data:{mime};base64,{logo_b64}"><span>Saha &amp; Pist</span></div>
            """,
            unsafe_allow_html=True,
        )

# --- 20 SANİYEDE BİR OTOMATİK YENİLENEN MAÇ LİSTESİ ---
@st.fragment(run_every=20)
def canli_mac_listesi(secilen_tarih, secilen_ligler, favoriler_futbol, tarih_iso):
    st.caption("🟢 Skorlar 20 saniyede bir otomatik yenilenir")
    maclar, hata = gunun_maclarini_getir(secilen_tarih.strftime("%Y%m%d"))
    if hata:
        st.error(f"Hata: {hata}")
        return

    gunun_maclari = [m for m in maclar if m["lig"] in secilen_ligler]
    if not gunun_maclari:
        st.info("Bu tarih ve lig filtresi için futbol maçı bulunamadı.")
        return

    siralama_map = coklu_siralama_haritasi_getir(tuple(sorted({m["lig"] for m in gunun_maclari})))
    favori_maclar = [m for m in gunun_maclari if m["ev"] in favoriler_futbol or m["deplasman"] in favoriler_futbol]
    kalan = [m for m in gunun_maclari if m not in favori_maclar]
    canli_maclar = [m for m in kalan if m.get("durum") == "live"]
    diger_maclar = [m for m in kalan if m.get("durum") != "live"]

    if favori_maclar:
        st.subheader("⭐ Favori Maçlarım")
        for mac in favori_maclar:
            st.caption(mac["lig"])
            mac_karti_ciz(mac, favoriler_futbol, siralama_map, tarih_iso)
        st.divider()

    if canli_maclar:
        st.subheader("🔴 Canlı Maçlar")
        for mac in canli_maclar:
            st.caption(mac["lig"])
            mac_karti_ciz(mac, favoriler_futbol, siralama_map, tarih_iso)
        st.divider()

    for lig in secilen_ligler:
        lig_maclari = [m for m in diger_maclar if m["lig"] == lig]
        if lig_maclari:
            st.subheader(lig)
            for mac in lig_maclari:
                mac_karti_ciz(mac, favoriler_futbol, siralama_map, tarih_iso)


favoriler = st.session_state["favoriler"]
AYLAR_TR = ["", "Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]

# --- YAN MENÜ: KİŞİSEL PROFİL & FİLTRELER ---
with st.sidebar:
    st.header("👤 Profil")
    girilen_profil = st.text_input(
        "Favori profilin",
        value=st.session_state["profil_adi"],
        placeholder="Örn: suat (kalıcı kayıt için)",
        help="Kendi profil adını yazarsan favorilerin sadece sana özel kaydedilir.",
    ).strip().lower()

    if girilen_profil != st.session_state["profil_adi"]:
        st.session_state["profil_adi"] = girilen_profil
        if girilen_profil:
            st.query_params["u"] = girilen_profil
        elif "u" in st.query_params:
            del st.query_params["u"]
        st.session_state["favoriler"] = favorileri_yukle(girilen_profil)
        st.rerun()

    if st.session_state["profil_adi"]:
        st.caption(f"✅ Aktif profil: **{st.session_state['profil_adi']}** (Kalıcı)")
    else:
        st.caption("ℹ️ Misafir modu (Kalıcı kayıt için profil adı yaz)")

    st.divider()
    st.header("Filtreler")
    secilen_ligler = st.multiselect("Futbol Ligleri", list(LIGLER.keys()), default=list(LIGLER.keys()))

# --- ÜST BAŞLIK & SAĞ ÜST BÜYÜTEÇ ---
with st.container(key="ust_bar"):
    baslik_col, ara_col = st.columns([5, 1], vertical_alignment="center")
    with baslik_col:
        st.markdown("<div class='uygulama-baslik'>⚡ Saha &amp; Pist</div>", unsafe_allow_html=True)
    with ara_col:
        if st.button("🔍", key="arama_btn", use_container_width=True):
            st.session_state["arama_acik"] = not st.session_state["arama_acik"]
            if not st.session_state["arama_acik"]:
                st.session_state["secilen_takim"] = None
            st.rerun()

# --- TAKIM PROFİLİ VEYA ANLIK ARAMA PANELİ ---
if st.session_state["secilen_takim"]:
    takim_profilini_ciz(st.session_state["secilen_takim"], favoriler["futbol"])
    st.stop()

if st.session_state["arama_acik"]:
    with st.container(border=True):
        tum_takimlar = tum_takimlari_getir()
        secilen = st.selectbox(
            "Takım ara",
            options=tum_takimlar,
            index=None,
            format_func=lambda t: f"{t['ad']} ({t['alt']})",
            placeholder="Takım yaz... (Örn: Fenerbahçe, Arsenal)",
            label_visibility="collapsed",
        )
        if secilen:
            st.session_state["secilen_takim"] = secilen
            st.session_state["arama_acik"] = False
            st.rerun()

# --- YATAY TARİH ÇUBUĞU ---
secilen_tarih = st.session_state["secilen_tarih"]
gunler = [secilen_tarih + timedelta(days=fark) for fark in (-2, -1, 0, 1, 2)]
gun_etiketleri = {g: f"{g.day} {AYLAR_TR[g.month]}" for g in gunler}

yeni_tarih = st.segmented_control(
    "Tarih",
    options=gunler,
    format_func=lambda g: gun_etiketleri[g],
    default=secilen_tarih,
    label_visibility="collapsed",
)
if yeni_tarih and yeni_tarih != secilen_tarih:
    st.session_state["secilen_tarih"] = yeni_tarih
    st.rerun()

tarih_iso = secilen_tarih.strftime("%Y-%m-%d")
sezon = secilen_tarih.year if secilen_tarih.month >= 7 else secilen_tarih.year - 1

# --- SPOR SEÇİMİ ---
ana_mod = st.segmented_control(
    "Spor",
    options=["⚽ Futbol", "🏎️ Formula 1"],
    default="⚽ Futbol",
    label_visibility="collapsed",
)

# ==================== FUTBOL ====================
if ana_mod == "⚽ Futbol":
    f_tab1, f_tab2, f_tab3 = st.tabs(["📅 Maçlar", "🏆 Puan Durumu", "⚔️ Eleme Turları"])
    with f_tab1:
        maclar_yan, _ = gunun_maclarini_getir(secilen_tarih.strftime("%Y%m%d"))
        with st.sidebar:
            st.divider()
            st.header("⭐ Favori Futbol Takımları")
            gunun_takimlari = sorted({m["ev"] for m in (maclar_yan or [])} | {m["deplasman"] for m in (maclar_yan or [])} | set(favoriler["futbol"]))
            yeni_futbol_fav = st.multiselect("Üstte sabitlenecek takımlar:", options=gunun_takimlari, default=favoriler["futbol"])
            if yeni_futbol_fav != favoriler["futbol"]:
                favoriler["futbol"] = yeni_futbol_fav
                favorileri_kaydet(favoriler)
                st.rerun()

        canli_mac_listesi(secilen_tarih, secilen_ligler, favoriler["futbol"], tarih_iso)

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

# ==================== FORMULA 1 ====================
elif ana_mod == "🏎️ Formula 1":
    f1_sekmesini_ciz(secilen_tarih, favoriler)
