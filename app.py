import json
import os
from datetime import date, datetime, timedelta, timezone
import requests
import streamlit as st

st.set_page_config(page_title="Maç & F1 Takip", page_icon="⚽", layout="centered")

FAVORI_DOSYASI = "favoriler.json"
API_URL = "https://v3.football.api-sports.io"
F1_API_URL = "https://api.jolpi.ca/ergast/f1"

LIGLER = {
    203: "Süper Lig",
    39: "Premier Lig",
    140: "La Liga",
    135: "Serie A",
}
LIG_AD_TO_ID = {v: k for k, v in LIGLER.items()}

API_KEY = st.secrets.get("API_KEY", "")
HEADERS = {"x-apisports-key": API_KEY}
TR_TZ = timezone(timedelta(hours=3))


# --- FAVORİ İŞLEMLERİ ---
def favorileri_yukle():
    if os.path.exists(FAVORI_DOSYASI):
        try:
            with open(FAVORI_DOSYASI, "r", encoding="utf-8") as f:
                veri = json.load(f)
                if isinstance(veri, list):
                    return {"futbol": veri, "f1": []}
                return veri
        except Exception:
            pass
    return {"futbol": [], "f1": []}


def favorileri_kaydet(favoriler):
    try:
        with open(FAVORI_DOSYASI, "w", encoding="utf-8") as f:
            json.dump(favoriler, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# --- FUTBOL API FONKSİYONLARI ---
@st.cache_data(ttl=300)
def gunun_maclarini_getir(tarih_str):
    url = f"{API_URL}/fixtures"
    params = {"date": tarih_str, "timezone": "Europe/Istanbul"}
    r = requests.get(url, headers=HEADERS, params=params, timeout=15)
    veri = r.json()

    if veri.get("errors"):
        return None, str(veri["errors"])

    maclar = []
    for item in veri.get("response", []):
        lig_id = item["league"]["id"]
        if lig_id not in LIGLER:
            continue

        fixture = item["fixture"]
        teams = item["teams"]
        goals = item["goals"]
        status = fixture["status"]["short"]

        if status == "NS":
            saat_bilgisi = datetime.fromisoformat(fixture["date"]).strftime("%H:%M")
            skor = "vs"
        elif status in ("FT", "AET", "PEN"):
            saat_bilgisi = "MS"
            skor = f"{goals['home']} - {goals['away']}"
        elif status in ("1H", "2H", "HT", "ET", "P"):
            dakika = fixture["status"].get("elapsed")
            saat_bilgisi = f"🔴 {dakika}'" if dakika else f"🔴 {status}"
            skor = f"{goals['home']} - {goals['away']}"
        else:
            saat_bilgisi = status
            skor = "vs"

        maclar.append({
            "id": fixture["id"],
            "lig": LIGLER[lig_id],
            "saat": saat_bilgisi,
            "ev": teams["home"]["name"],
            "ev_logo": teams["home"].get("logo", ""),
            "deplasman": teams["away"]["name"],
            "dep_logo": teams["away"].get("logo", ""),
            "skor": skor,
        })

    return maclar, None


@st.cache_data(ttl=300)
def mac_detaylarini_getir(fixture_id):
    kadro_r = requests.get(
        f"{API_URL}/fixtures/lineups",
        headers=HEADERS,
        params={"fixture": fixture_id},
        timeout=15,
    ).json()

    oyuncu_r = requests.get(
        f"{API_URL}/fixtures/players",
        headers=HEADERS,
        params={"fixture": fixture_id},
        timeout=15,
    ).json()

    return kadro_r.get("response", []), oyuncu_r.get("response", [])


@st.cache_data(ttl=3600)
def lig_puan_durumu_getir(lig_id, sezon):
    r = requests.get(
        f"{API_URL}/standings",
        headers=HEADERS,
        params={"league": lig_id, "season": sezon},
        timeout=15,
    )
    veri = r.json()
    if veri.get("errors"):
        return None, str(veri["errors"])
    resp = veri.get("response", [])
    if not resp:
        return [], None
    return resp[0]["league"]["standings"][0], None


# --- F1 API FONKSİYONLARI ---
def utc_to_tr(tarih_str, saat_str):
    if not tarih_str:
        return None, ""
    if not saat_str:
        return datetime.strptime(tarih_str, "%Y-%m-%d").date(), "Saat belirsiz"
    dt_utc = datetime.strptime(f"{tarih_str} {saat_str.replace('Z', '')}", "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    dt_tr = dt_utc.astimezone(TR_TZ)
    return dt_tr.date(), dt_tr.strftime("%H:%M")


@st.cache_data(ttl=3600)
def f1_takvim_getir(yil):
    try:
        r = requests.get(f"{F1_API_URL}/{yil}.json", timeout=15)
        return r.json()["MRData"]["RaceTable"]["Races"]
    except Exception:
        return []


@st.cache_data(ttl=600)
def f1_yaris_sonucu_getir(yil, round_no):
    try:
        r = requests.get(f"{F1_API_URL}/{yil}/{round_no}/results.json", timeout=15)
        races = r.json()["MRData"]["RaceTable"]["Races"]
        return races[0]["Results"] if races else []
    except Exception:
        return []


@st.cache_data(ttl=3600)
def f1_puan_durumu_getir(yil):
    try:
        d_r = requests.get(f"{F1_API_URL}/{yil}/driverStandings.json", timeout=15).json()
        c_r = requests.get(f"{F1_API_URL}/{yil}/constructorStandings.json", timeout=15).json()
        d_list = d_r["MRData"]["StandingsTable"]["StandingsLists"]
        c_list = c_r["MRData"]["StandingsTable"]["StandingsLists"]
        pilotlar = d_list[0]["DriverStandings"] if d_list else []
        takimlar = c_list[0]["ConstructorStandings"] if c_list else []
        return pilotlar, takimlar
    except Exception:
        return [], []


# --- FUTBOL ARAYÜZ ---
def detaylari_ciz(fixture_id):
    with st.spinner("Kadro ve oyuncu puanları yükleniyor..."):
        kadrolar, oyuncular = mac_detaylarini_getir(fixture_id)

    tab1, tab2 = st.tabs(["📋 Kadrolar", "⭐ Oyuncu Puanları"])

    with tab1:
        if not kadrolar:
            st.info("Kadro bilgisi henüz açıklanmadı (genelde maçtan 45-60 dk önce düşer).")
        else:
            c1, c2 = st.columns(2)
            for col, takim in zip([c1, c2], kadrolar):
                with col:
                    logo = takim["team"].get("logo", "")
                    logo_html = f"<img src='{logo}' width='22' style='vertical-align:middle; margin-right:6px;'>" if logo else ""
                    st.markdown(f"{logo_html}<b>{takim['team']['name']}</b>", unsafe_allow_html=True)
                    if takim.get("formation"):
                        st.caption(f"Diziliş: {takim['formation']}")
                    st.markdown("*İlk 11:*")
                    for p in takim.get("startXI", []):
                        oyuncu = p["player"]
                        st.write(f"`{oyuncu.get('number', '-')}` {oyuncu['name']}")
                    if takim.get("substitutes"):
                        with st.expander("Yedekler"):
                            for p in takim["substitutes"]:
                                oyuncu = p["player"]
                                st.write(f"`{oyuncu.get('number', '-')}` {oyuncu['name']}")

    with tab2:
        if not oyuncular:
            st.info("Oyuncu puanları maç başladıktan sonra oluşur.")
        else:
            for takim_blok in oyuncular:
                logo = takim_blok["team"].get("logo", "")
                logo_html = f"<img src='{logo}' width='22' style='vertical-align:middle; margin-right:6px;'>" if logo else ""
                st.markdown(f"{logo_html}<b>{takim_blok['team']['name']}</b>", unsafe_allow_html=True)
                liste = []
                for p in takim_blok.get("players", []):
                    stats = p["statistics"][0] if p.get("statistics") else {}
                    puan_str = stats.get("games", {}).get("rating")
                    if not puan_str:
                        continue
                    gol = stats.get("goals", {}).get("total") or 0
                    asist = stats.get("goals", {}).get("assists") or 0
                    liste.append((float(puan_str), p["player"]["name"], gol, asist))

                if not liste:
                    st.caption("Henüz puanlanmış oyuncu yok.")
                else:
                    liste.sort(reverse=True, key=lambda x: x[0])
                    for puan, isim, gol, asist in liste:
                        ek = ""
                        if gol:
                            ek += f" ⚽{gol}"
                        if asist:
                            ek += f" 🅰️{asist}"
                        st.write(f"**{puan:.1f}** — {isim}{ek}")
                st.divider()


def mac_karti_ciz(mac, favoriler):
    ev_yildiz = "⭐ " if mac["ev"] in favoriler else ""
    dep_yildiz = " ⭐" if mac["deplasman"] in favoriler else ""
    ev_logo = f"<img src='{mac['ev_logo']}' width='28' height='28' style='object-fit:contain;'>" if mac.get("ev_logo") else ""
    dep_logo = f"<img src='{mac['dep_logo']}' width='28' height='28' style='object-fit:contain;'>" if mac.get("dep_logo") else ""

    with st.container(border=True):
        st.markdown(
            f"""
            <div style="display:flex; align-items:center; justify-content:space-between; padding:4px 0;">
                <div style="flex:1; display:flex; align-items:center; justify-content:flex-end; gap:8px; text-align:right;">
                    <span style="font-weight:600; font-size:15px;">{ev_yildiz}{mac['ev']}</span>
                    {ev_logo}
                </div>
                <div style="min-width:78px; text-align:center; padding:0 8px;">
                    <div style="font-weight:700; font-size:16px; color:#ff4b4b;">{mac['skor']}</div>
                    <div style="font-size:12px; color:#888;">{mac['saat']}</div>
                </div>
                <div style="flex:1; display:flex; align-items:center; justify-content:flex-start; gap:8px; text-align:left;">
                    {dep_logo}
                    <span style="font-weight:600; font-size:15px;">{mac['deplasman']}{dep_yildiz}</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        acik_maclar = st.session_state.setdefault("acik_maclar", set())
        if mac["id"] in acik_maclar:
            if st.button("Detayları Gizle", key=f"kapat_{mac['id']}", use_container_width=True):
                acik_maclar.remove(mac["id"])
                st.rerun()
            detaylari_ciz(mac["id"])
        else:
            if st.button("📋 Kadro ve Puanları Gör", key=f"detay_{mac['id']}", use_container_width=True):
                acik_maclar.add(mac["id"])
                st.rerun()


# --- ANA UYGULAMA ---
st.title("🏆 Maç & F1 Takip")

if "favoriler" not in st.session_state:
    st.session_state["favoriler"] = favorileri_yukle()
if "secilen_tarih" not in st.session_state:
    st.session_state["secilen_tarih"] = date.today()

favoriler = st.session_state["favoriler"]

# Üst Tarih Seçici Çubuğu
t_col1, t_col2, t_col3 = st.columns([1, 3, 1])
with t_col1:
    if st
