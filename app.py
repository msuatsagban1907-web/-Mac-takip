import base64
import json
import os
from datetime import date, datetime, timedelta, timezone
import requests
import streamlit as st

st.set_page_config(page_title="Maç & F1 Takip", page_icon="⚽", layout="centered")

# --- MOBİL UYGULAMA GÖRÜNÜMÜ, ARKA PLAN VE CANLI ANİMASYON CSS ---
st.markdown(
    """
    <style>
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        [data-testid="stToolbar"] {visibility: hidden;}
        [data-testid="stDecoration"] {display: none;}
        header {background: transparent !important;}
        .block-container {
            padding-top: 1.5rem !important;
            padding-bottom: 2rem !important;
        }

        /* Modern Koyu Spor Temalı Arka Plan */
        .stApp {
            color: #f9fafb !important;
            background-color: #0b0f19;
            background-image:
                radial-gradient(circle at 15% 15%, rgba(255, 75, 75, 0.14) 0%, transparent 40%),
                radial-gradient(circle at 85% 20%, rgba(52, 152, 219, 0.14) 0%, transparent 42%),
                radial-gradient(circle at 50% 90%, rgba(46, 204, 113, 0.08) 0%, transparent 45%),
                linear-gradient(180deg, #0b0f19 0%, #111827 50%, #0b0f19 100%);
            background-attachment: fixed;
        }
        .stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp td, .stApp th, .stApp label {
            color: #ffffff !important;
        }

        /* Butonları koyu temaya uyumlu hale getir */
        .stButton > button {
            background-color: rgba(255, 255, 255, 0.08) !important;
            color: #ffffff !important;
            border: 1px solid rgba(255, 255, 255, 0.18) !important;
            border-radius: 10px !important;
        }
        .stButton > button:hover {
            background-color: rgba(255, 255, 255, 0.16) !important;
            border-color: rgba(255, 255, 255, 0.35) !important;
        }
        /* Küçük yıldız butonları şeffaf kalsın */
        .stButton > button[kind="tertiary"] {
            background-color: transparent !important;
            border: none !important;
        }

        /* Kartlara Hafif Cam Efekti (Glassmorphism) */
        [data-testid="stVerticalBlockBorderWrapper"] {
            background: rgba(20, 26, 40, 0.72) !important;
            backdrop-filter: blur(8px);
            border: 1px solid rgba(255, 255, 255, 0.08) !important;
            border-radius: 14px !important;
        }

        /* Yan Menü Arka Planı */
        [data-testid="stSidebar"] {
            background: rgba(11, 15, 25, 0.95) !important;
            border-right: 1px solid rgba(255, 255, 255, 0.06);
        }

        /* Canlı Maç Yanıp Sönen Nokta */
        @keyframes pulse-live {
            0%, 100% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.35; transform: scale(0.8); }
        }
        .live-dot {
            display: inline-block;
            width: 8px;
            height: 8px;
            background-color: #ff4b4b;
            border-radius: 50%;
            margin-right: 4px;
            vertical-align: middle;
            animation: pulse-live 1.2s ease-in-out infinite;
        }
        .durum-rozet {
            display: inline-block;
            font-size: 11px;
            font-weight: 600;
            padding: 2px 7px;
            border-radius: 999px;
            margin-top: 2px;
        }
        .rozet-live { background: rgba(255, 75, 75, 0.18); color: #ff4b4b; }
        .rozet-pre  { background: rgba(52, 152, 219, 0.18); color: #5dade2; }
        .rozet-post { background: rgba(128, 128, 128, 0.20); color: #bbb; }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- AÇILIŞ EKRANI (SPLASH SCREEN) ---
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
                @keyframes nefes {{
                    0%, 100% {{ transform: scale(1); }}
                    50% {{ transform: scale(1.06); }}
                }}
                @keyframes kapat {{
                    0% {{ opacity: 1; visibility: visible; }}
                    100% {{ opacity: 0; visibility: hidden; pointer-events: none; }}
                }}
                .splash-ekran {{
                    position: fixed;
                    inset: 0;
                    z-index: 999999;
                    background-color: #0b0f19;
                    display: flex;
                    flex-direction: column;
                    align-items: center;
                    justify-content: center;
                    gap: 16px;
                    animation: kapat 0.4s ease 1.5s forwards;
                }}
                .splash-ekran img {{
                    width: 120px;
                    height: 120px;
                    border-radius: 26px;
                    animation: nefes 1.2s ease-in-out infinite;
                    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5);
                }}
                .splash-ekran span {{
                    color: #ffffff;
                    font-size: 18px;
                    font-weight: 600;
                    letter-spacing: 0.5px;
                }}
            </style>
            <div class="splash-ekran">
                <img src="data:{mime};base64,{logo_b64}">
                <span>Maç & F1 Takip</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

FAVORI_DOSYASI = "favoriler.json"
API_URL = "https://v3.football.api-sports.io"
F1_API_URL = "https://api.jolpi.ca/ergast/f1"

LIGLER = {
    203: "Süper Lig",
    39: "Premier Lig",
    140: "La Liga",
    135: "Serie A",
    2: "Şampiyonlar Ligi",
    3: "Avrupa Ligi",
}
LIG_AD_TO_ID = {v: k for k, v in LIGLER.items()}
ESPN_SLUGS = {
    203: "tur.1",
    39: "eng.1",
    140: "esp.1",
    135: "ita.1",
    2: "uefa.champions",
    3: "uefa.europa",
}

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


def favori_degistir(kategori, isim):
    fav_liste = st.session_state["favoriler"][kategori]
    if isim in fav_liste:
        fav_liste.remove(isim)
    else:
        fav_liste.append(isim)
    favorileri_kaydet(st.session_state["favoriler"])
    st.rerun()


# --- TAKIM İSMİ EŞLEŞTİRME (SIRALAMA İÇİN) ---
def _isim_temizle(ad):
    ceviri = str.maketrans("çğıöşüÇĞİÖŞÜéèêáàâíìîóòôúùûñ", "cgiosucgiosueeeaaaiiiooouuun")
    temiz = ad.translate(ceviri).lower()
    for ek in [" fc", " sk", " fk", " cf", " ac", " sc", " afc", "fc ", "ac ", "as ", "cd ", "rc ", "sd "]:
        temiz = temiz.replace(ek, " ")
    return " ".join(temiz.split())


def takim_sira_bul(takim_adi, sira_sozlugu):
    if not sira_sozlugu:
        return None
    if takim_adi in sira_sozlugu:
        return sira_sozlugu[takim_adi]
    hedef = _isim_temizle(takim_adi)
    for k, sira in sira_sozlugu.items():
        k_temiz = _isim_temizle(k)
        if hedef == k_temiz or hedef in k_temiz or k_temiz in hedef:
            return sira
    return None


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
            durum = "pre"
        elif status in ("FT", "AET", "PEN"):
            saat_bilgisi = "MS"
            skor = f"{goals['home']} - {goals['away']}"
            durum = "post"
        elif status in ("1H", "2H", "HT", "ET", "P"):
            dakika = fixture["status"].get("elapsed")
            saat_bilgisi = f"{dakika}'" if dakika else status
            skor = f"{goals['home']} - {goals['away']}"
            durum = "live"
        else:
            saat_bilgisi = status
            skor = "vs"
            durum = "pre"

        venue = fixture.get("venue") or {}
        stadyum_adi = venue.get("name") or ""
        sehir = venue.get("city") or ""
        stadyum = f"{stadyum_adi}, {sehir}" if stadyum_adi and sehir else stadyum_adi

        maclar.append({
            "id": fixture["id"],
            "lig": LIGLER[lig_id],
            "saat": saat_bilgisi,
            "durum": durum,
            "ev": teams["home"]["name"],
            "ev_logo": teams["home"].get("logo", ""),
            "deplasman": teams["away"]["name"],
            "dep_logo": teams["away"].get("logo", ""),
            "skor": skor,
            "stadyum": stadyum,
        })

    return maclar, None


@st.cache_data(ttl=180)
def mac_detaylarini_getir(fixture_id):
    def _get(endpoint):
        try:
            r = requests.get(
                f"{API_URL}/{endpoint}",
                headers=HEADERS,
                params={"fixture": fixture_id},
                timeout=15,
            )
            return r.json().get("response", [])
        except Exception:
            return []

    olaylar = _get("fixtures/events")
    istatistikler = _get("fixtures/statistics")
    kadrolar = _get("fixtures/lineups")
    oyuncular = _get("fixtures/players")

    return olaylar, istatistikler, kadrolar, oyuncular


@st.cache_data(ttl=3600)
def lig_puan_durumu_getir(lig_id, sezon):
    slug = ESPN_SLUGS.get(lig_id)
    if not slug:
        return [], None
    try:
        r = requests.get(
            f"https://site.api.espn.com/apis/v2/sports/soccer/{slug}/standings",
            timeout=15,
        )
        veri = r.json()
        entries = veri["children"][0]["standings"]["entries"]
        sonuc = []
        for i, e in enumerate(entries, start=1):
            team = e.get("team", {})
            logos = team.get("logos", [])
            logo = logos[0]["href"] if logos else ""
            stats = {s["name"]: s.get("value") for s in e.get("stats", [])}
            sonuc.append({
                "rank": int(stats.get("rank") or i),
                "team": {"name": team.get("displayName", ""), "logo": logo},
                "all": {
                    "played": int(stats.get("gamesPlayed") or 0),
                    "win": int(stats.get("wins") or 0),
                    "draw": int(stats.get("ties") or 0),
                    "lose": int(stats.get("losses") or 0),
                },
                "goalsDiff": int(stats.get("pointDifferential") or 0),
                "points": int(stats.get("points") or 0),
            })
        sonuc.sort(key=lambda x: x["rank"])
        return sonuc, None
    except Exception as ex:
        return None, f"Puan durumu alınamadı: {ex}"


@st.cache_data(ttl=3600)
def eleme_turlarini_getir(lig_id, sezon):
    slug = ESPN_SLUGS.get(lig_id)
    if not slug:
        return {}, None
    bahar_yili = sezon + 1
    tarih_araligi = f"{bahar_yili}0201-{bahar_yili}0605"
    try:
        r = requests.get(
            f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard",
            params={"dates": tarih_araligi, "limit": 200},
            timeout=15,
        )
        events = r.json().get("events", [])
        turlar = {}
        for ev in events:
            comp = ev["competitions"][0]
            tur_adi = ev.get("season", {}).get("slug", "")
            notes = comp.get("notes", [])
            if notes and notes[0].get("headline"):
                tur_adi = notes[0]["headline"]
            elif not tur_adi:
                tur_adi = "Eleme Turu"

            tur_map = {
                "knockout-phase-play-offs": "Play-off Turu",
                "round-of-16": "Son 16 Turu",
                "quarterfinals": "Çeyrek Final",
                "semifinals": "Yarı Final",
                "final": "🏆 Final",
            }
            tur_baslik = tur_map.get(tur_adi.lower(), tur_adi)

            competitors = comp.get("competitors", [])
            if len(competitors) < 2:
                continue
            ev_sahibi = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0])
            deplasman = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1])

            durum_api = comp["status"]["type"]["state"]
            dt_utc = datetime.strptime(ev["date"][:16], "%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc)
            dt_tr = dt_utc.astimezone(TR_TZ)

            if durum_api == "pre":
                skor = "vs"
                zaman = dt_tr.strftime("%d.%m %H:%M")
                durum = "pre"
            elif durum_api == "post":
                skor = f"{ev_sahibi.get('score', '0')} - {deplasman.get('score', '0')}"
                zaman = f"MS ({dt_tr.strftime('%d.%m')})"
                durum = "post"
            else:
                skor = f"{ev_sahibi.get('score', '0')} - {deplasman.get('score', '0')}"
                zaman = comp["status"]["displayClock"]
                durum = "live"

            turlar.setdefault(tur_baslik, []).append({
                "ev": ev_sahibi["team"]["displayName"],
                "ev_logo": ev_sahibi["team"].get("logo", ""),
                "deplasman": deplasman["team"]["displayName"],
                "dep_logo": deplasman["team"].get("logo", ""),
                "skor": skor,
                "zaman": zaman,
                "durum": durum,
            })
        return turlar, None
    except Exception as ex:
        return {}, f"Eleme turları alınamadı: {ex}"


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


@st.cache_data(ttl=600)
def f1_siralama_sonucu_getir(yil, round_no):
    try:
        r = requests.get(f"{F1_API_URL}/{yil}/{round_no}/qualifying.json", timeout=15)
        races = r.json()["MRData"]["RaceTable"]["Races"]
        return races[0]["QualifyingResults"] if races else []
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
def detaylari_ciz(mac):
    if mac.get("stadyum"):
        st.caption(f"🏟️ {mac['stadyum']}")

    with st.spinner("Maç detayları yükleniyor..."):
        olaylar, istatistikler, kadrolar, oyuncular = mac_detaylarini_getir(mac["id"])

    tab_olay, tab_ist, tab_kadro, tab_puan = st.tabs([
        "⏱️ Olaylar", "📊 İstatistik", "📋 Kadro", "⭐ Puan"
    ])

    # --- 1. OLAYLAR (DAKİKA DAKİKA) ---
    with tab_olay:
        if not olaylar:
            st.info("Henüz maç olayı yok.")
        else:
            for ev in olaylar:
                dakika = ev.get("time", {}).get("elapsed")
                ek = ev.get("time", {}).get("extra")
                dk_str = f"{dakika}+{ek}'" if ek else f"{dakika}'"

                takim = ev.get("team", {}).get("name", "")
                oyuncu = ev.get("player", {}).get("name") or ""
                asist = ev.get("assist", {}).get("name") or ""
                tip = ev.get("type", "")
                detay = ev.get("detail", "")

                if tip == "Goal":
                    if "Own Goal" in detay:
                        metin = f"⚽ <b>{oyuncu}</b> <i>(Kendi Kalesine)</i>"
                    elif "Penalty" in detay:
                        metin = f"⚽ <b>{oyuncu}</b> <i>(Penaltı)</i>"
                    else:
                        asist_ek = f" <i>(Asist: {asist})</i>" if asist else ""
                        metin = f"⚽ <b>{oyuncu}</b>{asist_ek}"
                elif tip == "Card":
                    ikon = "🟥" if "Red" in detay else "🟨"
                    metin = f"{ikon} <b>{oyuncu}</b>"
                elif tip == "subst":
                    metin = f"🔄 ⬆️ <b>{asist}</b> / ⬇️ {oyuncu}"
                elif tip == "Var":
                    metin = f"📺 <b>VAR:</b> {detay} ({oyuncu})"
                else:
                    metin = f"• {detay} — {oyuncu}"

                ev_mi = takim == mac["ev"]
                hiza = "left" if ev_mi else "right"
                st.markdown(
                    f"""
                    <div style="display:flex; justify-content:{'flex-start' if ev_mi else 'flex-end'}; margin:6px 0;">
                        <div style="text-align:{hiza}; font-size:13px; background:rgba(255,255,255,0.06); padding:6px 10px; border-radius:8px; max-width:88%; color:#ffffff;">
                            <span style="color:#ff4b4b; font-weight:700;">{dk_str}</span> · <span style="opacity:0.7; font-size:11px;">{takim}</span><br>
                            {metin}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    # --- 2. İSTATİSTİKLER ---
    with tab_ist:
        if len(istatistikler) < 2:
            st.info("Maç istatistikleri henüz oluşmadı.")
        else:
            ev_stats = {s["type"]: s["value"] for s in istatistikler[0].get("statistics", [])}
            dep_stats = {s["type"]: s["value"] for s in istatistikler[1].get("statistics", [])}

            gosterilecekler = [
                ("Ball Possession", "Topla Oynama"),
                ("Total Shots", "Toplam Şut"),
                ("Shots on Goal", "İsabetli Şut"),
                ("Corner Kicks", "Korner"),
                ("Fouls", "Faul"),
                ("Offsides", "Ofsayt"),
                ("Yellow Cards", "Sarı Kart"),
                ("Red Cards", "Kırmızı Kart"),
                ("expected_goals", "Gol Beklentisi (xG)"),
            ]

            for api_ad, tr_ad in gosterilecekler:
                v1 = ev_stats.get(api_ad)
                v2 = dep_stats.get(api_ad)
                if v1 is None and v2 is None:
                    continue
                v1_str = "0" if v1 is None else str(v1)
                v2_str = "0" if v2 is None else str(v2)
                st.markdown(
                    f"""
                    <div style="display:flex; justify-content:space-between; align-items:center; padding:6px 4px; border-bottom:1px solid rgba(255,255,255,0.08); font-size:13px; color:#ffffff;">
                        <b style="width:25%; text-align:left;">{v1_str}</b>
                        <span style="width:50%; text-align:center; opacity:0.85;">{tr_ad}</span>
                        <b style="width:25%; text-align:right;">{v2_str}</b>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    # --- 3. KADROLAR ---
    with tab_kadro:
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

    # --- 4. OYUNCU PUANLARI ---
    with tab_puan:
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


def mac_satiri_html(
    ev, ev_logo, dep, dep_logo, skor, alt_yazi, favoriler,
    durum="pre", yildiz_goster=False, ev_sira=None, dep_sira=None
):
    ev_yildiz = "⭐ " if (yildiz_goster and ev in favoriler) else ""
    dep_yildiz = " ⭐" if (yildiz_goster and dep in favoriler) else ""
    ev_sira_html = f"<span style='font-size:11px; color:#9ca3af; font-weight:500; margin-right:4px;'>({ev_sira}.)</span>" if ev_sira else ""
    dep_sira_html = f"<span style='font-size:11px; color:#9ca3af; font-weight:500; margin-left:4px;'>({dep_sira}.)</span>" if dep_sira else ""
    ev_img = f"<img src='{ev_logo}' width='24' height='24' style='object-fit:contain;'>" if ev_logo else ""
    dep_img = f"<img src='{dep_logo}' width='24' height='24' style='object-fit:contain;'>" if dep_logo else ""

    if durum == "live":
        serit_renk = "#ff4b4b"
        skor_renk = "#ff4b4b"
        rozet_html = f"<span class='durum-rozet rozet-live'><span class='live-dot'></span>{alt_yazi}</span>"
    elif durum == "post":
        serit_renk = "#666666"
        skor_renk = "#ffffff"
        rozet_html = f"<span class='durum-rozet rozet-post'>{alt_yazi}</span>"
    else:
        serit_renk = "#3498db"
        skor_renk = "#d1d5db"
        rozet_html = f"<span class='durum-rozet rozet-pre'>{alt_yazi}</span>"

    return f"""
    <div style="display:flex; align-items:center; justify-content:space-between; padding:4px 4px 4px 8px; border-left:4px solid {serit_renk}; border-radius:4px;">
        <div style="flex:1; display:flex; align-items:center; justify-content:flex-end; gap:6px; text-align:right;">
            <span style="font-weight:600; font-size:13.5px; color:#ffffff;">{ev_yildiz}{ev_sira_html}{ev}</span>
            {ev_img}
        </div>
        <div style="min-width:74px; text-align:center; padding:0 4px;">
            <div style="font-weight:700; font-size:15px; color:{skor_renk};">{skor}</div>
            <div>{rozet_html}</div>
        </div>
        <div style="flex:1; display:flex; align-items:center; justify-content:flex-start; gap:6px; text-align:left;">
            {dep_img}
            <span style="font-weight:600; font-size:13.5px; color:#ffffff;">{dep}{dep_sira_html}{dep_yildiz}</span>
        </div>
    </div>
    """


def mac_karti_ciz(mac, favoriler, siralama_map=None):
    with st.container(border=True):
        ev_fav = mac["ev"] in favoriler
        dep_fav = mac["deplasman"] in favoriler

        lig_siralamasi = (siralama_map or {}).get(mac["lig"], {})
        ev_sira = takim_sira_bul(mac["ev"], lig_siralamasi)
        dep_sira = takim_sira_bul(mac["deplasman"], lig_siralamasi)

        c_sol, c_orta, c_sag = st.columns([0.7, 6.6, 0.7], vertical_alignment="center")
        with c_sol:
            if st.button(
                "⭐" if ev_fav else "☆",
                key=f"fav_ev_{mac['id']}",
                help=f"{mac['ev']} favorilerden çıkar" if ev_fav else f"{mac['ev']} favorilere ekle",
                type="tertiary",
            ):
                favori_degistir("futbol", mac["ev"])
        with c_orta:
            st.markdown(
                mac_satiri_html(
                    mac["ev"],
                    mac.get("ev_logo", ""),
                    mac["deplasman"],
                    mac.get("dep_logo", ""),
                    mac["skor"],
                    mac["saat"],
                    favoriler,
                    durum=mac.get("durum", "pre"),
                    yildiz_goster=False,
                    ev_sira=ev_sira,
                    dep_sira=dep_sira,
                ),
                unsafe_allow_html=True,
            )
        with c_sag:
            if st.button(
                "⭐" if dep_fav else "☆",
                key=f"fav_dep_{mac['id']}",
                help=f"{mac['deplasman']} favorilerden çıkar" if dep_fav else f"{mac['deplasman']} favorilere ekle",
                type="tertiary",
            ):
                favori_degistir("futbol", mac["deplasman"])

        acik_maclar = st.session_state.setdefault("acik_maclar", set())
        if mac["id"] in acik_maclar:
            if st.button("Detayları Gizle", key=f"kapat_{mac['id']}", use_container_width=True):
                acik_maclar.remove(mac["id"])
                st.rerun()
            detaylari_ciz(mac)
        else:
            if st.button("📊 Maç Detayları", key=f"detay_{mac['id']}", use_container_width=True):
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
    if st.button("◀", use_container_width=True, help="Önceki Gün"):
        st.session_state["secilen_tarih"] -= timedelta(days=1)
        st.rerun()
with t_col2:
    yeni_tarih = st.date_input(
        "Tarih",
        value=st.session_state["secilen_tarih"],
        label_visibility="collapsed",
    )
    if yeni_tarih != st.session_state["secilen_tarih"]:
        st.session_state["secilen_tarih"] = yeni_tarih
        st.rerun()
with t_col3:
    if st.button("▶", use_container_width=True, help="Sonraki Gün"):
        st.session_state["secilen_tarih"] += timedelta(days=1)
        st.rerun()

secilen_tarih = st.session_state["secilen_tarih"]
sezon = secilen_tarih.year if secilen_tarih.month >= 7 else secilen_tarih.year - 1

with st.sidebar:
    st.header("Filtreler")
    secilen_ligler = st.multiselect("Futbol Ligleri", list(LIGLER.values()), default=list(LIGLER.values()))

ana_tab1, ana_tab2 = st.tabs(["⚽ Futbol", "🏎️ Formula 1"])

# ==================== FUTBOL SEKMESİ ====================
with ana_tab1:
    if not API_KEY:
        st.error("API_KEY bulunamadı. Streamlit Cloud > Settings > Secrets bölümünden eklemelisin.")
    else:
        f_tab1, f_tab2, f_tab3 = st.tabs(["📅 Maçlar", "🏆 Puan Durumu", "⚔️ Eleme Turları"])

        with f_tab1:
            if st.button("🔄 Skorları Yenile", use_container_width=True):
                gunun_maclarini_getir.clear()
                mac_detaylarini_getir.clear()
                st.rerun()

            maclar, hata = gunun_maclarini_getir(secilen_tarih.strftime("%Y-%m-%d"))
            if hata:
                st.error(f"API Hatası: {hata}")
            else:
                gunun_maclari = [m for m in maclar if m["lig"] in secilen_ligler]

                # O gün maçı olan liglerin puan sıralamasını hazırla
                siralama_map = {}
                for lig_adi in {m["lig"] for m in gunun_maclari}:
                    p_liste, _ = lig_puan_durumu_getir(LIG_AD_TO_ID[lig_adi], sezon)
                    if p_liste:
                        siralama_map[lig_adi] = {s["team"]["name"]: s["rank"] for s in p_liste}

                with st.sidebar:
                    st.divider()
                    st.header("⭐ Favori Futbol Takımları")
                    gunun_takimlari = sorted({m["ev"] for m in maclar} | {m["deplasman"] for m in maclar} | set(favoriler["futbol"]))
                    yeni_futbol_fav = st.multiselect(
                        "Üstte sabitlenecek takımlar:",
                        options=gunun_takimlari,
                        default=favoriler["futbol"],
                    )
                    if yeni_futbol_fav != favoriler["futbol"]:
                        favoriler["futbol"] = yeni_futbol_fav
                        favorileri_kaydet(favoriler)
                        st.rerun()

                if not gunun_maclari:
                    st.info("Bu tarih ve lig filtresi için futbol maçı bulunamadı.")
                else:
                    favori_maclar = [
                        m for m in gunun_maclari
                        if m["ev"] in favoriler["futbol"] or m["deplasman"] in favoriler["futbol"]
                    ]
                    kalan_maclar = [m for m in gunun_maclari if m not in favori_maclar]

                    canli_maclar = [m for m in kalan_maclar if m.get("durum") == "live"]
                    diger_maclar = [m for m in kalan_maclar if m.get("durum") != "live"]

                    if favori_maclar:
                        st.subheader("⭐ Favori Maçlarım")
                        for mac in favori_maclar:
                            st.caption(mac["lig"])
                            mac_karti_ciz(mac, favoriler["futbol"], siralama_map)
                        st.divider()

                    if canli_maclar:
                        st.subheader("🔴 Canlı Maçlar")
                        for mac in canli_maclar:
                            st.caption(mac["lig"])
                            mac_karti_ciz(mac, favoriler["futbol"], siralama_map)
                        st.divider()

                    for lig in secilen_ligler:
                        lig_maclari = [m for m in diger_maclar if m["lig"] == lig]
                        if lig_maclari:
                            st.subheader(lig)
                            for mac in lig_maclari:
                                mac_karti_ciz(mac, favoriler["futbol"], siralama_map)

        with f_tab2:
            secilen_puan_ligi = st.selectbox("Lig Seç", list(LIGLER.values()))
            lig_id = LIG_AD_TO_ID[secilen_puan_ligi]
            puan_listesi, p_hata = lig_puan_durumu_getir(lig_id, sezon)

            if p_hata:
                st.error(f"API Hatası: {p_hata}")
            elif not puan_listesi:
                st.info("Bu lig ve sezon için puan durumu bulunamadı.")
            else:
                avrupa_kupasi = lig_id in (2, 3)
                if avrupa_kupasi:
                    st.caption("🟢 İlk 8: Son 16  |  🔵 9–24: Play-off  |  🔴 25–36: Elendi")

                satirlar = ""
                for s in puan_listesi:
                    sira = s["rank"]
                    takim_adi = s["team"]["name"]
                    logo = s["team"].get("logo", "")
                    yildiz = "⭐ " if takim_adi in favoriler["futbol"] else ""
                    logo_html = f"<img src='{logo}' width='20' height='20' style='object-fit:contain; vertical-align:middle; margin-right:6px;'>" if logo else ""
                    av = s["goalsDiff"]
                    av_str = f"+{av}" if av > 0 else str(av)

                    renk_stil = ""
                    if avrupa_kupasi:
                        if sira <= 8:
                            renk_stil = "border-left: 4px solid #2ecc71;"
                        elif sira <= 24:
                            renk_stil = "border-left: 4px solid #3498db;"
                        else:
                            renk_stil = "border-left: 4px solid #e74c3c;"

                    satirlar += f"""
                    <tr style="border-bottom: 1px solid rgba(255,255,255,0.08); {renk_stil}">
                        <td style="padding:8px 4px; text-align:center; width:26px;"><b>{sira}</b></td>
                        <td style="padding:8px 4px; text-align:left;">{logo_html}{yildiz}{takim_adi}</td>
                        <td style="padding:8px 4px; text-align:center; width:34px;">{s['all']['played']}</td>
                        <td style="padding:8px 4px; text-align:center; width:38px;">{av_str}</td>
                        <td style="padding:8px 4px; text-align:center; width:36px;"><b>{s['points']}</b></td>
                    </tr>
                    """

                st.markdown(
                    f"""
                    <table style="width:100%; border-collapse:collapse; font-size:14px;">
                        <thead>
                            <tr style="border-bottom: 2px solid rgba(255,255,255,0.16); font-size:12px; opacity:0.8;">
                                <th style="padding:6px 4px; text-align:center;">#</th>
                                <th style="padding:6px 4px; text-align:left;">Takım</th>
                                <th style="padding:6px 4px; text-align:center;">O</th>
                                <th style="padding:6px 4px; text-align:center;">Av</th>
                                <th style="padding:6px 4px; text-align:center;">P</th>
                            </tr>
                        </thead>
                        <tbody>
                            {satirlar}
                        </tbody>
                    </table>
                    """,
                    unsafe_allow_html=True,
                )

        with f_tab3:
            secilen_kupa = st.selectbox("Turnuva Seç", ["Şampiyonlar Ligi", "Avrupa Ligi"])
            turlar, e_hata = eleme_turlarini_getir(LIG_AD_TO_ID[secilen_kupa], sezon)
            if e_hata:
                st.error(e_hata)
            elif not turlar:
                st.info(f"{secilen_kupa} {sezon}-{sezon + 1} eleme turları henüz başlamadı veya eşleşmeler belirlenmedi.")
            else:
                for tur_adi, tur_maclari in turlar.items():
                    st.subheader(tur_adi)
                    for m in tur_maclari:
                        with st.container(border=True):
                            st.markdown(
                                mac_satiri_html(
                                    m["ev"],
                                    m["ev_logo"],
                                    m["deplasman"],
                                    m["dep_logo"],
                                    m["skor"],
                                    m["zaman"],
                                    favoriler["futbol"],
                                    durum=m.get("durum", "pre"),
                                    yildiz_goster=True,
                                ),
                                unsafe_allow_html=True,
                            )

# ==================== FORMULA 1 SEKMESİ ====================
with ana_tab2:
    yil = secilen_tarih.year
    yarislar = f1_takvim_getir(yil)
    pilotlar, takimlar = f1_puan_durumu_getir(yil)

    with st.sidebar:
        st.divider()
        st.header("⭐ Favori F1 Pilotları")
        pilot_isimleri = sorted({f"{p['Driver']['givenName']} {p['Driver']['familyName']}" for p in pilotlar} | set(favoriler["f1"]))
        yeni_f1_fav = st.multiselect(
            "Vurgulanacak pilotlar:",
            options=pilot_isimleri,
            default=favoriler["f1"],
        )
        if yeni_f1_fav != favoriler["f1"]:
            favoriler["f1"] = yeni_f1_fav
            favorileri_kaydet(favoriler)
            st.rerun()

    seans_map = [
        ("FirstPractice", "1. Antrenman"),
        ("SecondPractice", "2. Antrenman"),
        ("ThirdPractice", "3. Antrenman"),
        ("SprintQualifying", "Sprint Sıralama"),
        ("Sprint", "Sprint Yarışı"),
        ("Qualifying", "Sıralama Turları"),
    ]

    gunun_seanslari = []
    for yaris in yarislar:
        for key, ad in seans_map:
            if key in yaris:
                s_tarih, s_saat = utc_to_tr(yaris[key].get("date"), yaris[key].get("time"))
                if s_tarih == secilen_tarih:
                    gunun_seanslari.append((s_saat, yaris["raceName"], ad, yaris["Circuit"]["circuitName"]))
        y_tarih, y_saat = utc_to_tr(yaris.get("date"), yaris.get("time"))
        if y_tarih == secilen_tarih:
            gunun_seanslari.append((y_saat, yaris["raceName"], "🏁 BÜYÜK YARIŞ", yaris["Circuit"]["circuitName"]))

    if gunun_seanslari:
        st.subheader(f"📅 {secilen_tarih.strftime('%d.%m.%Y')} F1 Programı")
        for saat, gp, seans, pist in sorted(gunun_seanslari):
            with st.container(border=True):
                st.markdown(f"**{saat} — {gp} ({seans})**")
                st.caption(f"📍 {pist}")
        st.divider()

    f1_alt1, f1_alt2 = st.tabs(["🗓️ Takvim & Sonuçlar", "🏆 Puan Durumu"])

    with f1_alt1:
        if not yarislar:
            st.info(f"{yil} sezonu için F1 takvimi bulunamadı.")
        else:
            acik_f1 = st.session_state.setdefault("acik_f1", set())
            bugun = date.today()
            for yaris in yarislar:
                y_tarih, y_saat = utc_to_tr(yaris.get("date"), yaris.get("time"))
                q_tarih, _ = utc_to_tr(
                    yaris.get("Qualifying", {}).get("date"),
                    yaris.get("Qualifying", {}).get("time"),
                )
                r_no = yaris["round"]
                yaris_tamamlandi = bool(y_tarih and y_tarih <= bugun)
                siralama_tamamlandi = bool(q_tarih and q_tarih <= bugun) or yaris_tamamlandi
                durum_ikon = "✅" if yaris_tamamlandi else ("🟡" if siralama_tamamlandi else "⏳")

                with st.container(border=True):
                    c1, c2 = st.columns([3, 1.5])
                    c1.markdown(f"**{durum_ikon} {r_no}. {yaris['raceName']}**")
                    c1.caption(f"📍 {yaris['Circuit']['circuitName']}")
                    c2.markdown(f"<div style='text-align: right;'><b>{y_tarih.strftime('%d.%m.%Y') if y_tarih else '-'}</b><br>{y_saat}</div>", unsafe_allow_html=True)

                    if siralama_tamamlandi:
                        if r_no in acik_f1:
                            if st.button("Sonuçları Gizle", key=f"f1_kapat_{r_no}", use_container_width=True):
                                acik_f1.remove(r_no)
                                st.rerun()

                            tab_yaris, tab_siralama = st.tabs(["🏁 Yarış", "⏱️ Sıralama"])

                            with tab_yaris:
                                sonuclar = f1_yaris_sonucu_getir(yil, r_no)
                                if not sonuclar:
                                    st.caption("Yarış sonuçları henüz sisteme düşmedi.")
                                else:
                                    for s in sonuclar:
                                        isim = f"{s['Driver']['givenName']} {s['Driver']['familyName']}"
                                        yildiz = "⭐ " if isim in favoriler["f1"] else ""
                                        takim = s["Constructor"]["name"]
                                        puan = s["points"]
                                        st.write(f"**{s['position']}.** {yildiz}{isim} *({takim})* — **{puan} puan**")

                            with tab_siralama:
                                q_sonuclar = f1_siralama_sonucu_getir(yil, r_no)
                                if not q_sonuclar:
                                    st.caption("Sıralama turları sonuçları henüz sisteme düşmedi.")
                                else:
                                    for q in q_sonuclar:
                                        isim = f"{q['Driver']['givenName']} {q['Driver']['familyName']}"
                                        yildiz = "⭐ " if isim in favoriler["f1"] else ""
                                        takim = q["Constructor"]["name"]
                                        derece = q.get("Q3") or q.get("Q2") or q.get("Q1") or "-"
                                        st.write(f"**{q['position']}.** {yildiz}{isim} *({takim})* — `{derece}`")
                        else:
                            if st.button("🏁 Sonuçları Gör", key=f"f1_ac_{r_no}", use_container_width=True):
                                acik_f1.add(r_no)
                                st.rerun()

    with f1_alt2:
        p_tab, t_tab = st.tabs(["Pilotlar", "Takımlar"])
        with p_tab:
            if not pilotlar:
                st.info("Pilotlar puan durumu henüz oluşmadı.")
            else:
                for p in pilotlar:
                    isim = f"{p['Driver']['givenName']} {p['Driver']['familyName']}"
                    yildiz = "⭐ " if isim in favoriler["f1"] else ""
                    takim = p["Constructors"][0]["name"] if p.get("Constructors") else ""
                    st.write(f"**{p['position']}.** {yildiz}{isim} *({takim})* — **{p['points']} puan**")
        with t_tab:
            if not takimlar:
                st.info("Takımlar puan durumu henüz oluşmadı.")
            else:
                for t in takimlar:
                    st.write(f"**{t['position']}.** {t['Constructor']['name']} — **{t['points']} puan**")
