import base64
import os
from datetime import datetime, timedelta
import streamlit as st
import streamlit.components.v1 as components
from config import LIGLER, TR_TZ, cookie_baslat, favorileri_kaydet, favorileri_yukle
from api.espn import (
    canli_puan_durumu_hesapla,
    coklu_siralama_haritasi_getir,
    eleme_turlarini_getir,
    gunun_maclarini_getir,
    lig_kralliklari_getir,
    tum_takimlari_getir,
)
from ui.f1 import f1_sekmesini_ciz
from ui.futbol import (
    krallik_tablosu_ciz,
    mac_detay_ekrani_ciz,
    mac_karti_ciz,
    mac_satiri_html,
    puan_tablosu_ciz,
    takim_profilini_ciz,
)

st.set_page_config(page_title="Saha & Pist", page_icon="⚡", layout="centered")


@st.cache_data
def _css_oku():
    if os.path.exists("style.css"):
        with open("style.css", "r", encoding="utf-8") as f:
            return f.read()
    return ""


css_icerik = _css_oku()
if css_icerik:
    st.markdown(f"<style>{css_icerik}</style>", unsafe_allow_html=True)

# --- URL TARİH PARAMETRESİ ---
if "t" in st.query_params:
    st.session_state["acilis_gosterildi"] = True
    try:
        st.session_state["secilen_tarih"] = datetime.strptime(st.query_params["t"], "%Y-%m-%d").date()
    except Exception:
        pass
    del st.query_params["t"]
    st.rerun()

# --- STATE BAŞLATMA (TR SAAT DİLİMİ + COOKIE) ---
bugun_tr = datetime.now(TR_TZ).date()
st.session_state.setdefault("favoriler", favorileri_yukle())
st.session_state.setdefault("secilen_tarih", bugun_tr)
st.session_state.setdefault("arama_acik", False)
st.session_state.setdefault("secilen_takim", None)
st.session_state.setdefault("secilen_mac", None)
st.session_state.setdefault("secilen_lig", None)
cookie_baslat()

# --- HIZLANDIRILMIŞ AÇILIŞ EKRANI ---
if "acilis_gosterildi" not in st.session_state:
    st.session_state["acilis_gosterildi"] = True
    logo_yolu, mime = None, None
    for dosya, tip in [
        ("logo.jpg", "image/jpeg"),
        ("logo.png", "image/png"),
        ("logo.png .JPG", "image/jpeg"),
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
                @keyframes nefes {{ 0%, 100% {{ transform: scale(1); }} 50% {{ transform: scale(1.05); }} }}
                @keyframes kapat {{ 0% {{ opacity: 1; visibility: visible; }} 100% {{ opacity: 0; visibility: hidden; pointer-events: none; }} }}
                .splash-ekran {{ position: fixed; inset: 0; z-index: 999999; background-color: #0b0f19; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 16px; animation: kapat 0.25s ease 0.5s forwards; }}
                .splash-ekran img {{ width: 110px; height: 110px; border-radius: 24px; animation: nefes 0.8s ease-in-out infinite; box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5); }}
                .splash-ekran span {{ color: #ffffff; font-size: 18px; font-weight: 600; letter-spacing: 0.5px; }}
            </style>
            <div class="splash-ekran"><img src="data:{mime};base64,{logo_b64}"><span>Saha &amp; Pist</span></div>
            """,
            unsafe_allow_html=True,
        )


def _geri_kaydirma_bagla():
    components.html(
        """
        <script>
        try {
            const w = window.parent;
            if (!w.history.state || !w.history.state.sahaPistAlt) {
                w.history.pushState({ sahaPistAlt: true }, "");
            }
            if (w._sahaPistPop) {
                w.removeEventListener("popstate", w._sahaPistPop);
            }
            w._sahaPistPop = function () {
                const btn = w.document.querySelector('[class*="st-key-geri_bar_"] button');
                if (btn) btn.click();
            };
            w.addEventListener("popstate", w._sahaPistPop);
        } catch (e) {}
        </script>
        """,
        height=0,
    )


def _lig_baslik_butonu(lig_adi, key_ek, kucuk=False):
    sinif = "lig_btn_kucuk" if kucuk else "lig_btn_buyuk"
    with st.container(key=f"{sinif}_{key_ek}"):
        if st.button(f"{lig_adi} ›", key=f"lb_{key_ek}", type="tertiary"):
            st.session_state["secilen_lig"] = lig_adi
            st.rerun()


# --- LİG DETAY (PUAN DURUMU + KRALLIK + AVRUPA ELEME) ---
def lig_detay_ekrani_ciz(lig_adi, sezon, favoriler_futbol):
    with st.container(key="geri_bar_lig"):
        c_geri, c_baslik = st.columns([1, 8], vertical_alignment="center")
        with c_geri:
            if st.button("←", key="lig_geri_btn", type="tertiary"):
                st.session_state["secilen_lig"] = None
                st.rerun()
        with c_baslik:
            st.markdown(f"<div class='geri-bar-baslik'>🏆 {lig_adi}</div>", unsafe_allow_html=True)

    slug = LIGLER[lig_adi]
    avrupa_mi = slug in ("uefa.champions", "uefa.europa", "uefa.europa.conf")

    secenekler = ["📊 Tablo", "⚔️ Eleme Turları", "⚽ Gol", "🎯 Asist"] if avrupa_mi else ["📊 Tablo", "⚽ Gol Krallığı", "🎯 Asist Krallığı"]
    puan_alt_mod = (
        st.segmented_control(
            "Lig Alt Mod",
            options=secenekler,
            default="📊 Tablo",
            label_visibility="collapsed",
        )
        or "📊 Tablo"
    )

    if puan_alt_mod == "📊 Tablo":
        puan_listesi, p_hata = canli_puan_durumu_hesapla(slug)
        if p_hata:
            st.error(p_hata)
        elif not puan_listesi:
            st.info("Bu lig için puan durumu bulunamadı.")
        else:
            st.caption("💡 Takım adına dokunarak fikstür ve kadrosunu açabilirsin")
            puan_tablosu_ciz(puan_listesi, slug, favoriler_futbol)

    elif puan_alt_mod == "⚔️ Eleme Turları":
        turlar, e_hata = eleme_turlarini_getir(slug, sezon)
        if e_hata:
            st.error(e_hata)
        elif not turlar:
            st.info(f"{lig_adi} {sezon}-{sezon + 1} eleme turları henüz başlamadı veya eşleşmeler belirlenmedi.")
        else:
            for tur_adi, tur_maclari in turlar.items():
                st.subheader(tur_adi)
                for m in tur_maclari:
                    with st.container(border=True):
                        st.markdown(
                            mac_satiri_html(
                                m["ev"], m["ev_logo"], m["deplasman"], m["dep_logo"],
                                m["skor"], m["zaman"], favoriler_futbol, durum=m.get("durum", "pre"),
                            ),
                            unsafe_allow_html=True,
                        )
    else:
        (goller, asistler), k_hata = lig_kralliklari_getir(slug)
        if k_hata:
            st.error(k_hata)
        elif "Gol" in puan_alt_mod:
            krallik_tablosu_ciz(goller, baslik_ikon="⚽")
        else:
            krallik_tablosu_ciz(asistler, baslik_ikon="🎯")


# --- MAÇ LİSTESİ ÇİZİMİ ---
def mac_listesini_ciz(secilen_tarih, secilen_ligler, favoriler_futbol, canli_yenile=False):
    if canli_yenile:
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
            _lig_baslik_butonu(mac["lig"], f"fav_{mac['id']}", kucuk=True)
            mac_karti_ciz(mac, favoriler_futbol, siralama_map)
        st.divider()

    if canli_maclar:
        st.subheader("🔴 Canlı Maçlar")
        for mac in canli_maclar:
            _lig_baslik_butonu(mac["lig"], f"canli_{mac['id']}", kucuk=True)
            mac_karti_ciz(mac, favoriler_futbol, siralama_map)
        st.divider()

    for lig in secilen_ligler:
        lig_maclari = [m for m in diger_maclar if m["lig"] == lig]
        if lig_maclari:
            _lig_baslik_butonu(lig, f"ana_{LIGLER[lig]}", kucuk=False)
            for mac in lig_maclari:
                mac_karti_ciz(mac, favoriler_futbol, siralama_map)


@st.fragment(run_every=20)
def canli_mac_listesi_fragment(secilen_tarih, secilen_ligler, favoriler_futbol):
    mac_listesini_ciz(secilen_tarih, secilen_ligler, favoriler_futbol, canli_yenile=True)


favoriler = st.session_state["favoriler"]
AYLAR_TR = ["", "Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]
secilen_tarih = st.session_state["secilen_tarih"]
sezon = secilen_tarih.year if secilen_tarih.month >= 7 else secilen_tarih.year - 1

with st.sidebar:
    st.header("Filtreler")
    secilen_ligler = st.multiselect("Futbol Ligleri", list(LIGLER.keys()), default=list(LIGLER.keys()))

# --- ALT EKRAN YÖNLENDİRME (Tek Kaydırma ile Geri Dönüş) ---
if st.session_state.get("secilen_takim"):
    _geri_kaydirma_bagla()
    takim_profilini_ciz(st.session_state["secilen_takim"], favoriler["futbol"])
    st.stop()

if st.session_state.get("secilen_mac"):
    _geri_kaydirma_bagla()
    mac_detay_ekrani_ciz(st.session_state["secilen_mac"], favoriler["futbol"])
    st.stop()

if st.session_state.get("secilen_lig"):
    _geri_kaydirma_bagla()
    lig_detay_ekrani_ciz(st.session_state["secilen_lig"], sezon, favoriler["futbol"])
    st.stop()

# --- ÜST BAŞLIK & SAĞ ÜST BÜYÜTEÇ ---
with st.container(key="ust_bar"):
    baslik_col, ara_col = st.columns([5, 1], vertical_alignment="center")
    with baslik_col:
        st.markdown("<div class='uygulama-baslik'>⚡ Saha &amp; Pist</div>", unsafe_allow_html=True)
    with ara_col:
        if st.button("🔍", key="arama_btn", use_container_width=True):
            st.session_state["arama_acik"] = not st.session_state["arama_acik"]
            st.rerun()

# --- ANLIK ARAMA PANELİ (LİGLER + TAKIMLAR) ---
if st.session_state["arama_acik"]:
    with st.container(border=True):
        tum_takimlar = tum_takimlari_getir()
        arama_secenekleri = [
            {"tip": "lig", "ad": lig_adi, "alt": "Lig · Puan Durumu"}
            for lig_adi in LIGLER.keys()
        ] + [
            {"tip": "takim", **t}
            for t in tum_takimlar
        ]
        secilen = st.selectbox(
            "Lig veya takım ara",
            options=arama_secenekleri,
            index=None,
            format_func=lambda x: f"🏆 {x['ad']} ({x['alt']})" if x["tip"] == "lig" else f"⚽ {x['ad']} ({x['alt']})",
            placeholder="Lig veya takım yaz... (Örn: Süper Lig, Fenerbahçe)",
            label_visibility="collapsed",
        )
        if secilen:
            st.session_state["arama_acik"] = False
            if secilen["tip"] == "lig":
                st.session_state["secilen_lig"] = secilen["ad"]
            else:
                st.session_state["secilen_takim"] = secilen
            st.rerun()

# --- YATAY TARİH ÇUBUĞU + HIZLI TAKVİM ---
gunler = [secilen_tarih + timedelta(days=fark) for fark in (-2, -1, 0, 1, 2)]
gun_etiketleri = {g: f"{g.day} {AYLAR_TR[g.month]}" for g in gunler}

with st.container(key="tarih_bar"):
    t_col, takvim_col = st.columns([6, 1], vertical_alignment="center")
    with t_col:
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
    with takvim_col:
        with st.popover("📅", use_container_width=True):
            takvim_tarih = st.date_input("Tarih Seç", value=secilen_tarih, label_visibility="collapsed")
            if takvim_tarih != secilen_tarih:
                st.session_state["secilen_tarih"] = takvim_tarih
                st.rerun()
            if secilen_tarih != bugun_tr:
                if st.button("Bugüne Dön", use_container_width=True):
                    st.session_state["secilen_tarih"] = bugun_tr
                    st.rerun()

# --- SPOR SEÇİMİ ---
ana_mod = (
    st.segmented_control(
        "Spor",
        options=["⚽ Futbol", "🏎️ Formula 1"],
        default="⚽ Futbol",
        label_visibility="collapsed",
    )
    or "⚽ Futbol"
)

# ==================== FUTBOL ====================
if ana_mod == "⚽ Futbol":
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

    if secilen_tarih == bugun_tr:
        canli_mac_listesi_fragment(secilen_tarih, secilen_ligler, favoriler["futbol"])
    else:
        mac_listesini_ciz(secilen_tarih, secilen_ligler, favoriler["futbol"], canli_yenile=False)

# ==================== FORMULA 1 ====================
elif ana_mod == "🏎️ Formula 1":
    f1_sekmesini_ciz(secilen_tarih, favoriler)
