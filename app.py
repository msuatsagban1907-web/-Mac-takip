import json
import os
from datetime import date, timedelta
import streamlit as st

# Sayfa ayarları
st.set_page_config(page_title="Maç Takip", page_icon="⚽", layout="centered")

FAVORI_DOSYASI = "favoriler.json"
LIGLER = ["Süper Lig", "Premier Lig", "La Liga", "Serie A"]


# --- FAVORİ İŞLEMLERİ ---
def favorileri_yukle():
    if os.path.exists(FAVORI_DOSYASI):
        with open(FAVORI_DOSYASI, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def favorileri_kaydet(favoriler):
    with open(FAVORI_DOSYASI, "w", encoding="utf-8") as f:
        json.dump(favoriler, f, ensure_ascii=False, indent=2)


# --- ÖRNEK VERİ (İleride burayı API ile değiştireceğiz) ---
def maclari_getir(secilen_tarih):
    bugun = date.today()
    yarin = bugun + timedelta(days=1)
    dun = bugun - timedelta(days=1)

    tum_maclar = {
        dun: [
            {"lig": "Süper Lig", "saat": "MS", "ev": "Beşiktaş", "deplasman": "Trabzonspor", "skor": "2 - 1"},
            {"lig": "Premier Lig", "saat": "MS", "ev": "Chelsea", "deplasman": "Manchester United", "skor": "1 - 1"},
            {"lig": "La Liga", "saat": "MS", "ev": "Atletico Madrid", "deplasman": "Sevilla", "skor": "3 - 0"},
        ],
        bugun: [
            {"lig": "Süper Lig", "saat": "19:00", "ev": "Fenerbahçe", "deplasman": "Galatasaray", "skor": "vs"},
            {"lig": "Süper Lig", "saat": "16:00", "ev": "Başakşehir", "deplasman": "Göztepe", "skor": "1 - 0"},
            {"lig": "Premier Lig", "saat": "18:30", "ev": "Arsenal", "deplasman": "Liverpool", "skor": "vs"},
            {"lig": "Premier Lig", "saat": "15:30", "ev": "Manchester City", "deplasman": "Tottenham", "skor": "2 - 2"},
            {"lig": "La Liga", "saat": "22:00", "ev": "Real Madrid", "deplasman": "Barcelona", "skor": "vs"},
            {"lig": "Serie A", "saat": "20:45", "ev": "Inter", "deplasman": "Milan", "skor": "vs"},
            {"lig": "Serie A", "saat": "17:00", "ev": "Juventus", "deplasman": "Napoli", "skor": "0 - 1"},
        ],
        yarin: [
            {"lig": "Süper Lig", "saat": "20:00", "ev": "Samsunspor", "deplasman": "Konyaspor", "skor": "vs"},
            {"lig": "La Liga", "saat": "21:00", "ev": "Valencia", "deplasman": "Real Betis", "skor": "vs"},
            {"lig": "Serie A", "saat": "19:30", "ev": "Roma", "deplasman": "Lazio", "skor": "vs"},
        ],
    }
    return tum_maclar.get(secilen_tarih, [])


# --- ARAYÜZ BİLEŞENİ ---
def mac_karti_ciz(mac, favoriler):
    ev_yildiz = "⭐ " if mac["ev"] in favoriler else ""
    dep_yildiz = " ⭐" if mac["deplasman"] in favoriler else ""

    with st.container(border=True):
        col1, col2, col3, col4 = st.columns([1.2, 3, 1.5, 3])
        col1.caption(f"🕒 {mac['saat']}")
        col2.markdown(f"<div style='text-align: right;'><b>{ev_yildiz}{mac['ev']}</b></div>", unsafe_allow_html=True)
        col3.markdown(f"<div style='text-align: center; color: #ff4b4b;'><b>{mac['skor']}</b></div>", unsafe_allow_html=True)
        col4.markdown(f"<div style='text-align: left;'><b>{mac['deplasman']}{dep_yildiz}</b></div>", unsafe_allow_html=True)


# --- ANA UYGULAMA ---
st.title("⚽ Maç Takip")

favoriler = favorileri_yukle()

# Sol Menü (Filtreler ve Favoriler)
with st.sidebar:
    st.header("Filtreler")
    secilen_tarih = st.date_input("Tarih Seç", value=date.today())
    secilen_ligler = st.multiselect("Ligler", LIGLER, default=LIGLER)

    st.divider()
    st.header("⭐ Favori Takımlar")

    # Örnek verideki tüm takımları seçenek olarak topla
    ornek_takimlar = [
        "Fenerbahçe", "Galatasaray", "Beşiktaş", "Trabzonspor", "Başakşehir",
        "Arsenal", "Liverpool", "Manchester City", "Chelsea", "Manchester United",
        "Real Madrid", "Barcelona", "Atletico Madrid",
        "Inter", "Milan", "Juventus", "Napoli", "Roma", "Lazio"
    ]

    yeni_favoriler = st.multiselect(
        "Üstte sabitlenecek takımlar:",
        options=sorted(ornek_takimlar),
        default=[t for t in favoriler if t in ornek_takimlar]
    )

    if yeni_favoriler != favoriler:
        favorileri_kaydet(yeni_favoriler)
        st.rerun()

# Seçilen günün ve liglerin maçlarını filtrele
gunun_maclari = [
    m for m in maclari_getir(secilen_tarih)
    if m["lig"] in secilen_ligler
]

if not gunun_maclari:
    st.info("Bu tarih ve lig filtresi için kayıtlı maç bulunamadı. (Dün, bugün veya yarını seçerek test edebilirsin.)")
else:
    # Maçları favori ve diğerleri diye ayır
    favori_maclar = [
        m for m in gunun_maclari
        if m["ev"] in favoriler or m["deplasman"] in favoriler
    ]
    diger_maclar = [m for m in gunun_maclari if m not in favori_maclar]

    # 1. Blok: Favori Takımların Maçları (En Üstte)
    if favori_maclar:
        st.subheader("⭐ Favori Maçlarım")
        for mac in favori_maclar:
            st.caption(mac["lig"])
            mac_karti_ciz(mac, favoriler)
        st.divider()

    # 2. Blok: Diğer Maçlar (Liglere Göre Gruplu)
    for lig in secilen_ligler:
        lig_maclari = [m for m in diger_maclar if m["lig"] == lig]
        if lig_maclari:
            st.subheader(lig)
            for mac in lig_maclari:
                mac_karti_ciz(mac, favoriler)
