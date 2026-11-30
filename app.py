import base64
import copy
import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote
import requests
import streamlit as st

st.set_page_config(page_title="Maç & F1 Takip", page_icon="⚽", layout="centered")

FAVORI_DOSYASI = "favoriler.json"
ESPN_BASE = "https://site.api.espn.com/apis"
ESPN_SEARCH_URL = "https://site.web.api.espn.com/apis/search/v2"
F1_API_URL = "https://api.jolpi.ca/ergast/f1"

LIGLER = {
    "Süper Lig": "tur.1",
    "Premier Lig": "eng.1",
    "La Liga": "esp.1",
    "Serie A": "ita.1",
    "Şampiyonlar Ligi": "uefa.champions",
    "Avrupa Ligi": "uefa.europa",
}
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


# --- SATIR İÇİ YILDIZ TIKLAMASINI YAKALA ---
if "t" in st.query_params:
    try:
        st.session_state["secilen_tarih"] = datetime.strptime(st.query_params["t"], "%Y-%m-%d").date()
    except Exception:
        pass

if "fav" in st.query_params:
    st.session_state["acilis_gosterildi"] = True
    fav_takim = st.query_params["fav"]
    fav_veri = favorileri_yukle()
    if fav_takim in fav_veri["futbol"]:
        fav_veri["futbol"].remove(fav_takim)
    else:
        fav_veri["futbol"].append(fav_takim)
    favorileri_kaydet(fav_veri)
    st.session_state["favoriler"] = fav_veri
    st.query_params.clear()
    st.rerun()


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
            padding-top: 1.2rem !important;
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

        /* Butonları koyu temaya uyumlu ve kompakt hale getir */
        .stButton > button {
            background-color: rgba(255, 255, 255, 0.08) !important;
            color: #ffffff !important;
            border: 1px solid rgba(255, 255, 255, 0.16) !important;
            border-radius: 8px !important;
            padding: 0.2rem 0.5rem !important;
            min-height: 28px !important;
            font-size: 12.5px !important;
        }
        .stButton > button:hover {
            background-color: rgba(255, 255, 255, 0.16) !important;
            border-color: rgba(255, 255, 255, 0.35) !important;
        }

        /* Kartlara Hafif Cam Efekti ve Sıkı 2 Satırlık Boşluk */
        [data-testid="stVerticalBlockBorderWrapper"] {
            background: rgba(20, 26, 40, 0.72) !important;
            backdrop-filter: blur(8px);
            border: 1px solid rgba(255, 255, 255, 0.08) !important;
            border-radius: 11px !important;
            padding: 6px 8px !important;
        }
        [data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlock"] {
            gap: 0.35rem !important;
        }

        /* Yan Menü Arka Planı */
        [data-testid="stSidebar"] {
            background: rgba(11, 15, 25, 0.95) !important;
            border-right: 1px solid rgba(255, 255, 255, 0.06);
        }

        /* Satır içi favori yıldız linki */
        a.fav-star {
            text-decoration: none !important;
            font-size: 13px;
            line-height: 1;
            padding: 0 2px;
            color: #facc15 !important;
        }
        a.fav-star-empty {
            text-decoration: none !important;
            font-size: 13px;
            line-height: 1;
            padding: 0 2px;
            color: #9ca3af !important;
        }

        /* Canlı Maç Yanıp Sönen Nokta */
        @keyframes pulse-live {
            0%, 100% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.35; transform: scale(0.8); }
        }
        .live-dot {
            display: inline-block;
            width: 7px;
            height: 7px;
            background-color: #ff4b4b;
            border-radius: 50%;
            margin-right: 4px;
            vertical-align: middle;
            animation: pulse-live 1.2s ease-in-out infinite;
        }
        .durum-rozet {
            display: inline-block;
            font-size: 10px;
            font-weight: 600;
            padding: 1px 6px;
            border-radius: 999px;
            margin-top: 1px;
        }
        .rozet-live { background: rgba(255, 75, 75, 0.18); color: #ff4b4b; }
        .rozet-pre  { background: rgba(52, 152, 219, 0.18); color: #5dade2; }
        .rozet-post { background: rgba(128, 128, 128, 0.20); color: #bbb; }

        /* Form Rozetleri */
        .form-kutu {
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 26px;
            height: 26px;
            border-radius: 6px;
            font-size: 12px;
            font-weight: 700;
            color: #ffffff;
            margin: 0 3px;
        }
        .form-G { background-color: #2ecc71; }
        .form-B { background-color: #6b7280; }
        .form-M { background-color: #e74c3c; }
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


# --- ARAMA & TAKIM/OYUNCU PROFİL API FONKSİYONLARI ---
@st.cache_data(ttl=600)
def espn_arama_yap(sorgu):
    takimlar = []
    oyuncular = []
    try:
        r = requests.get(
            ESPN_SEARCH_URL,
            params={"query": sorgu, "limit": 12},
            timeout=12,
        )
        veri = r.json()
        for grup in veri.get("results", []):
            g_tip = grup.get("type")
            for item in grup.get("contents", []):
                if item.get("sport") != "soccer":
                    continue
                uid = item.get("uid", "")
                resim = (item.get("image") or {}).get("default") or ""
                if g_tip == "team":
                    takim_id = uid.split("t:")[-1] if "t:" in uid else ""
                    if not takim_id:
                        continue
                    takimlar.append({
                        "id": takim_id,
                        "ad": item.get("displayName", ""),
                        "alt": item.get("subtitle", ""),
                        "logo": resim,
                    })
                elif g_tip == "player":
                    oyuncu_id = uid.split("a:")[-1] if "a:" in uid else ""
                    oyuncular.append({
                        "id": oyuncu_id,
                        "ad": item.get("displayName", ""),
                        "alt": item.get("subtitle", ""),
                        "foto": resim,
                    })
    except Exception:
        pass
    return takimlar, oyuncular


@st.cache_data(ttl=600)
def takim_profili_getir(takim_id):
    def _bilgi():
        try:
            r = requests.get(f"{ESPN_BASE}/site/v2/sports/soccer/all/teams/{takim_id}", timeout=12)
            return r.json().get("team", {})
        except Exception:
            return {}

    def _fikstur_gecmis():
        try:
            r = requests.get(f"{ESPN_BASE}/site/v2/sports/soccer/all/teams/{takim_id}/schedule", timeout=12)
            return r.json().get("events", [])
        except Exception:
            return []

    def _fikstur_gelecek():
        try:
            r = requests.get(
                f"{ESPN_BASE}/site/v2/sports/soccer/all/teams/{takim_id}/schedule",
                params={"fixture": "true"},
                timeout=12,
            )
            return r.json().get("events", [])
        except Exception:
            return []

    with ThreadPoolExecutor(max_workers=3) as executor:
        f_b = executor.submit(_bilgi)
        f_gec = executor.submit(_fikstur_gecmis)
        f_gel = executor.submit(_fikstur_gelecek)
        bilgi = f_b.result()
        gecmis = f_gec.result()
        gelecek = f_gel.result()

    # Takımın kendi lig slug'ını bul (örn: tur.1, eng.1)
    lig_slug = (bilgi.get("defaultLeague") or {}).get("slug") or ""
    denenecek_sluglar = [s for s in [lig_slug, "all", "uefa.champions", "uefa.europa"] if s]

    kadro = []
    for sl in denenecek_sluglar:
        try:
            r = requests.get(f"{ESPN_BASE}/site/v2/sports/soccer/{sl}/teams/{takim_id}/roster", timeout=12)
            ham = r.json().get("athletes", [])
            if ham:
                if isinstance(ham[0], dict) and "items" in ham[0]:
                    for grup in ham:
                        kadro.extend(grup.get("items", []))
                else:
                    kadro = ham
                break
        except Exception:
            continue

    birlesik = {}
    for ev in (gecmis + gelecek):
        ev_id = ev.get("id")
        if ev_id:
            birlesik[ev_id] = ev
    fikstur = list(birlesik.values())

    return bilgi, fikstur, kadro


@st.cache_data(ttl=600)
def avrupa_kadrosu_getir(takim_id):
    avrupa_kupalari = [
        ("uefa.champions", "Şampiyonlar Ligi"),
        ("uefa.europa", "Avrupa Ligi"),
        ("uefa.europa.conf", "Konferans Ligi"),
    ]

    def _cek(slug, ad):
        try:
            r = requests.get(f"{ESPN_BASE}/site/v2/sports/soccer/{slug}/teams/{takim_id}/roster", timeout=10)
            ham = r.json().get("athletes", [])
            if not ham:
                return None, None
            liste = []
            if isinstance(ham[0], dict) and "items" in ham[0]:
                for grup in ham:
                    liste.extend(grup.get("items", []))
            else:
                liste = ham
            return (ad, liste) if liste else (None, None)
        except Exception:
            return None, None

    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = [executor.submit(_cek, slug, ad) for slug, ad in avrupa_kupalari]
        for future in futures:
            kupa_adi, liste = future.result()
            if liste:
                return kupa_adi, liste
    return None, []


def kadro_tablosu_ciz(kadro):
    mevkiler = {
        "🧤 Kaleciler": [],
        "🛡️ Defans": [],
        "🎯 Orta Saha": [],
        "⚽ Forvet": [],
    }

    for p in kadro:
        pos = p.get("position") or {}
        pos_ad = (pos.get("name") or "").lower()
        pos_kis = (pos.get("abbreviation") or "").upper()

        if "goalkeeper" in pos_ad or pos_kis in ("G", "GK"):
            mevkiler["🧤 Kaleciler"].append(p)
        elif "defender" in pos_ad or pos_kis in ("D", "DF", "CB", "LB", "RB"):
            mevkiler["🛡️ Defans"].append(p)
        elif "forward" in pos_ad or "striker" in pos_ad or pos_kis in ("F", "FW", "ST", "CF"):
            mevkiler["⚽ Forvet"].append(p)
        else:
            mevkiler["🎯 Orta Saha"].append(p)

    for mevki_baslik, oyuncular in mevkiler.items():
        if not oyuncular:
            continue

        st.markdown(f"**{mevki_baslik}**")
        satirlar = ""
        for p in oyuncular:
            ad = p.get("displayName", "-")
            no = p.get("jersey", "")
            no_ek = f"<span style='opacity:0.55; font-size:11px; margin-right:4px;'>#{no}</span>" if no else ""

            stat_map = {}
            for cat in (p.get("statistics") or {}).get("splits", {}).get("categories", []):
                for st_item in cat.get("stats", []):
                    stat_map[st_item.get("name")] = st_item.get("value", 0)

            mac_s = int(stat_map.get("appearances") or 0)
            gol_s = int(stat_map.get("totalGoals") or 0)
            asist_s = int(stat_map.get("goalAssists") or 0)
            sari_s = int(stat_map.get("yellowCards") or 0)
            kirmizi_s = int(stat_map.get("redCards") or 0)

            satirlar += (
                f"<tr style='border-bottom:1px solid rgba(255,255,255,0.08);'>"
                f"<td style='padding:6px 3px; text-align:left;'>{no_ek}{ad}</td>"
                f"<td style='padding:6px 2px; text-align:center; width:28px;'>{mac_s}</td>"
                f"<td style='padding:6px 2px; text-align:center; width:28px;'><b>{gol_s}</b></td>"
                f"<td style='padding:6px 2px; text-align:center; width:28px;'>{asist_s}</td>"
                f"<td style='padding:6px 2px; text-align:center; width:26px; color:#facc15;'>{sari_s}</td>"
                f"<td style='padding:6px 2px; text-align:center; width:26px; color:#ff4b4b;'>{kirmizi_s}</td>"
                f"</tr>"
            )

        st.markdown(
            f"<table style='width:100%; border-collapse:collapse; font-size:12px; margin-bottom:12px;'>"
            f"<thead>"
            f"<tr style='border-bottom:2px solid rgba(255,255,255,0.16); font-size:11px; opacity:0.85;'>"
            f"<th style='padding:5px 3px; text-align:left;'>Oyuncu</th>"
            f"<th style='padding:5px 2px; text-align:center;'>M</th>"
            f"<th style='padding:5px 2px; text-align:center;'>⚽</th>"
            f"<th style='padding:5px 2px; text-align:center;'>🎯</th>"
            f"<th style='padding:5px 2px; text-align:center;'>🟨</th>"
            f"<th style='padding:5px 2px; text-align:center;'>🟥</th>"
            f"</tr>"
            f"</thead>"
            f"<tbody>{satirlar}</tbody>"
            f"</table>",
            unsafe_allow_html=True,
        )


def takim_profilini_ciz(takim_secim, favoriler_list):
    if st.button("← Aramaya / Ana Sayfaya Dön", use_container_width=True):
        st.session_state["secilen_takim"] = None
        st.rerun()

    with st.spinner("Takım bilgileri yükleniyor..."):
        bilgi, fikstur, kadro = takim_profili_getir(takim_secim["id"])

    takim_adi = bilgi.get("displayName") or takim_secim["ad"]
    logos = bilgi.get("logos", [])
    logo_url = logos[0]["href"] if logos else takim_secim.get("logo", "")

    # Son 5 Maç Formunu Hesapla
    biten_maclar = []
    for ev in fikstur:
        comp = ev.get("competitions", [{}])[0]
        durum_api = comp.get("status", {}).get("type", {}).get("state")
        if durum_api != "post":
            continue
        competitors = comp.get("competitors", [])
        if len(competitors) < 2:
            continue
        biz = next((c for c in competitors if str(c.get("id")) == str(takim_secim["id"])), None)
        rakip = next((c for c in competitors if str(c.get("id")) != str(takim_secim["id"])), None)
        if not biz or not rakip:
            continue
        try:
            s_biz = int(biz.get("score", {}).get("value", biz.get("score", 0)))
            s_rakip = int(rakip.get("score", {}).get("value", rakip.get("score", 0)))
            sonuc = "G" if s_biz > s_rakip else ("M" if s_biz < s_rakip else "B")
            biten_maclar.append((ev.get("date", ""), sonuc))
        except Exception:
            continue

    biten_maclar.sort(key=lambda x: x[0])
    son_5 = [x[1] for x in biten_maclar[-5:]]

    form_html = "".join(f"<span class='form-kutu form-{s}'>{s}</span>" for s in son_5)
    if not form_html:
        form_html = "<span style='font-size:12px; opacity:0.65;'>Son 5 maç verisi bulunamadı</span>"

    logo_img = f"<img src='{logo_url}' width='82' height='82' style='object-fit:contain; margin-bottom:8px;'>" if logo_url else ""

    st.markdown(
        f"<div style='text-align:center; padding:14px 10px; background:rgba(20,26,40,0.75); border:1px solid rgba(255,255,255,0.1); border-radius:14px; margin-bottom:12px;'>"
        f"{logo_img}"
        f"<h2 style='margin:4px 0 10px 0; font-size:22px;'>{takim_adi}</h2>"
        f"<div style='font-size:11px; opacity:0.7; margin-bottom:6px;'>Son 5 Maç Formu</div>"
        f"<div>{form_html}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )

    tab_fikstur, tab_kadro = st.tabs(["📅 Fikstür", "👥 Kadro"])

    # --- 1. FİKSTÜR SEKMESİ ---
    with tab_fikstur:
        if not fikstur:
            st.info("Bu takım için fikstür bilgisi bulunamadı.")
        else:
            sirali_fikstur = sorted(fikstur, key=lambda x: x.get("date", ""))
            for ev in sirali_fikstur:
                comp = ev.get("competitions", [{}])[0]
                competitors = comp.get("competitors", [])
                if len(competitors) < 2:
                    continue
                ev_s = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0])
                dep_s = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1])

                ev_ad = ev_s.get("team", {}).get("displayName", "")
                dep_ad = dep_s.get("team", {}).get("displayName", "")
                ev_l = (ev_s.get("team", {}).get("logos") or [{}])[0].get("href", "") or ev_s.get("team", {}).get("logo", "")
                dep_l = (dep_s.get("team", {}).get("logos") or [{}])[0].get("href", "") or dep_s.get("team", {}).get("logo", "")

                status_type = comp.get("status", {}).get("type", {})
                durum_api = status_type.get("state", "pre")
                dt_utc = datetime.strptime(ev["date"][:16], "%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc)
                dt_tr = dt_utc.astimezone(TR_TZ)

                def _skor_str(c):
                    sc = c.get("score")
                    if isinstance(sc, dict):
                        return sc.get("displayValue", "0")
                    return str(sc) if sc is not None else "0"

                if durum_api == "pre":
                    skor = "vs"
                    alt_yazi = dt_tr.strftime("%d.%m.%Y %H:%M")
                    durum = "pre"
                elif durum_api == "post":
                    skor = f"{_skor_str(ev_s)} - {_skor_str(dep_s)}"
                    alt_yazi = f"MS ({dt_tr.strftime('%d.%m')})"
                    durum = "post"
                else:
                    skor = f"{_skor_str(ev_s)} - {_skor_str(dep_s)}"
                    alt_yazi = "İY" if status_type.get("name") == "STATUS_HALFTIME" else (comp["status"].get("displayClock") or "CANLI")
                    durum = "live"

                with st.container(border=True):
                    st.markdown(
                        mac_satiri_html(ev_ad, ev_l, dep_ad, dep_l, skor, alt_yazi, favoriler_list, durum=durum),
                        unsafe_allow_html=True,
                    )

    # --- 2. KADRO SEKMESİ ---
    with tab_kadro:
        k_lig_tab, k_avrupa_tab = st.tabs(["🏆 Lig", "🌍 Avrupa"])

        with k_lig_tab:
            if not kadro:
                st.info("Bu takım için lig kadrosu bulunamadı.")
            else:
                kadro_tablosu_ciz(kadro)

        with k_avrupa_tab:
            kupa_adi, avrupa_kadro = avrupa_kadrosu_getir(takim_secim["id"])
            if not avrupa_kadro:
                st.info("Bu takım için bu sezon Avrupa kupası kadro istatistiği bulunamadı.")
            else:
                st.caption(f"🏆 {kupa_adi} İstatistikleri")
                kadro_tablosu_ciz(avrupa_kadro)


# --- FUTBOL API FONKSİYONLARI (ESPN - ÜCRETSİZ & ANAHTARSIZ) ---
def _tek_lig_maclarini_getir(lig_adi, slug, tarih_str):
    lig_maclari = []
    try:
        r = requests.get(
            f"{ESPN_BASE}/site/v2/sports/soccer/{slug}/scoreboard",
            params={"dates": tarih_str},
            timeout=12,
        )
        events = r.json().get("events", [])
    except Exception:
        return lig_maclari

    for ev in events:
        comp = ev["competitions"][0]
        competitors = comp.get("competitors", [])
        if len(competitors) < 2:
            continue

        ev_sahibi = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0])
        deplasman = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1])

        status_type = comp["status"]["type"]
        durum_api = status_type["state"]
        dt_utc = datetime.strptime(ev["date"][:16], "%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc)
        dt_tr = dt_utc.astimezone(TR_TZ)

        if durum_api == "pre":
            saat_bilgisi = dt_tr.strftime("%H:%M")
            skor = "vs"
            durum = "pre"
        elif durum_api == "post":
            saat_bilgisi = "MS"
            skor = f"{ev_sahibi.get('score', '0')} - {deplasman.get('score', '0')}"
            durum = "post"
        else:
            if status_type.get("name") == "STATUS_HALFTIME" or (status_type.get("shortDetail") or "").upper() == "HT":
                saat_bilgisi = "İY"
            else:
                saat_bilgisi = comp["status"].get("displayClock") or "CANLI"
            skor = f"{ev_sahibi.get('score', '0')} - {deplasman.get('score', '0')}"
            durum = "live"

        venue = comp.get("venue") or {}
        stadyum_adi = venue.get("fullName") or ""
        sehir = (venue.get("address") or {}).get("city") or ""
        stadyum = f"{stadyum_adi}, {sehir}" if stadyum_adi and sehir else stadyum_adi

        lig_maclari.append({
            "id": ev["id"],
            "lig": lig_adi,
            "slug": slug,
            "saat": saat_bilgisi,
            "durum": durum,
            "ev": ev_sahibi["team"]["displayName"],
            "ev_logo": ev_sahibi["team"].get("logo", ""),
            "deplasman": deplasman["team"]["displayName"],
            "dep_logo": deplasman["team"].get("logo", ""),
            "skor": skor,
            "stadyum": stadyum,
        })

    return lig_maclari


@st.cache_data(ttl=120)
def gunun_maclarini_getir(tarih_str):
    maclar = []
    with ThreadPoolExecutor(max_workers=len(LIGLER)) as executor:
        futures = [
            executor.submit(_tek_lig_maclarini_getir, lig_adi, slug, tarih_str)
            for lig_adi, slug in LIGLER.items()
        ]
        for future in futures:
            try:
                maclar.extend(future.result())
            except Exception:
                continue
    return maclar, None


@st.cache_data(ttl=120)
def mac_detaylarini_getir(slug, event_id):
    try:
        r = requests.get(
            f"{ESPN_BASE}/site/v2/sports/soccer/{slug}/summary",
            params={"event": event_id},
            timeout=15,
        )
        veri = r.json()
        olaylar = veri.get("keyEvents", [])
        istatistikler = veri.get("boxscore", {}).get("teams", [])
        kadrolar = veri.get("rosters", [])
        return olaylar, istatistikler, kadrolar
    except Exception:
        return [], [], []


def _lig_puan_durumu_ham(slug):
    try:
        r = requests.get(
            f"{ESPN_BASE}/v2/sports/soccer/{slug}/standings",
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
def lig_puan_durumu_getir(slug):
    return _lig_puan_durumu_ham(slug)


@st.cache_data(ttl=3600)
def coklu_siralama_haritasi_getir(lig_adlari_tuple):
    siralama_map = {}
    if not lig_adlari_tuple:
        return siralama_map

    with ThreadPoolExecutor(max_workers=len(lig_adlari_tuple)) as executor:
        future_map = {
            executor.submit(_lig_puan_durumu_ham, LIGLER[lig_adi]): lig_adi
            for lig_adi in lig_adlari_tuple
        }
        for future, lig_adi in future_map.items():
            try:
                p_liste, _ = future.result()
                if p_liste:
                    siralama_map[lig_adi] = {s["team"]["name"]: s["rank"] for s in p_liste}
            except Exception:
                continue
    return siralama_map


def canli_puan_durumu_hesapla(slug):
    puan_listesi, hata = lig_puan_durumu_getir(slug)
    if hata or not puan_listesi:
        return None, hata

    tablo = copy.deepcopy(puan_listesi)
    takim_map = {s["team"]["name"]: s for s in tablo}
    for s in tablo:
        s["eski_sira"] = s["rank"]
        s["canli"] = False

    bugun_maclar, _ = gunun_maclarini_getir(date.today().strftime("%Y%m%d"))
    canli_var = False
    for m in (bugun_maclar or []):
        if m["slug"] != slug or m.get("durum") != "live":
            continue
        try:
            g1, g2 = [int(x.strip()) for x in m["skor"].split("-")]
        except Exception:
            continue

        ev_row = takim_map.get(m["ev"])
        dep_row = takim_map.get(m["deplasman"])
        if ev_row and dep_row:
            canli_var = True
            ev_row["canli"] = True
            dep_row["canli"] = True
            ev_row["all"]["played"] += 1
            dep_row["all"]["played"] += 1
            ev_row["goalsDiff"] += (g1 - g2)
            dep_row["goalsDiff"] += (g2 - g1)
            if g1 > g2:
                ev_row["points"] += 3
            elif g2 > g1:
                dep_row["points"] += 3
            else:
                ev_row["points"] += 1
                dep_row["points"] += 1

    if canli_var:
        tablo.sort(key=lambda x: (-x["points"], -x["goalsDiff"], x["eski_sira"]))
        for idx, s in enumerate(tablo, start=1):
            s["rank"] = idx

    return tablo, None


@st.cache_data(ttl=3600)
def eleme_turlarini_getir(slug, sezon):
    bahar_yili = sezon + 1
    tarih_araligi = f"{bahar_yili}0201-{bahar_yili}0605"
    try:
        r = requests.get(
            f"{ESPN_BASE}/site/v2/sports/soccer/{slug}/scoreboard",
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

            status_type = comp["status"]["type"]
            durum_api = status_type["state"]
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
                if status_type.get("name") == "STATUS_HALFTIME" or (status_type.get("shortDetail") or "").upper() == "HT":
                    zaman = "İY"
                else:
                    zaman = comp["status"].get("displayClock") or "CANLI"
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
def puan_tablosu_ciz(puan_listesi, slug, favoriler_list, vurgulu_takimlar=None):
    avrupa_kupasi = slug in ("uefa.champions", "uefa.europa")
    if avrupa_kupasi:
        st.caption("🟢 İlk 8: Son 16  |  🔵 9–24: Play-off  |  🔴 25–36: Elendi")

    vurgulu = set(vurgulu_takimlar or [])
    satirlar = ""
    for s in puan_listesi:
        sira = s["rank"]
        takim_adi = s["team"]["name"]
        logo = s["team"].get("logo", "")
        yildiz = "⭐ " if takim_adi in favoriler_list else ""
        logo_html = f"<img src='{logo}' width='18' height='18' style='object-fit:contain; vertical-align:middle; margin-right:5px;'>" if logo else ""
        av = s["goalsDiff"]
        av_str = f"+{av}" if av > 0 else str(av)

        canli_nokta = "<span class='live-dot'></span>" if s.get("canli") else ""
        eski = s.get("eski_sira", sira)
        ok = " 🔼" if sira < eski else (" 🔽" if sira > eski else "")

        renk_stil = ""
        if avrupa_kupasi:
            if sira <= 8:
                renk_stil = "border-left: 3px solid #2ecc71;"
            elif sira <= 24:
                renk_stil = "border-left: 3px solid #3498db;"
            else:
                renk_stil = "border-left: 3px solid #e74c3c;"

        arka_plan = "background: rgba(52, 152, 219, 0.22);" if takim_adi in vurgulu else ""

        satirlar += (
            f"<tr style='border-bottom: 1px solid rgba(255,255,255,0.08); {renk_stil} {arka_plan}'>"
            f"<td style='padding:6px 3px; text-align:center; width:34px;'><b>{sira}</b>{ok}</td>"
            f"<td style='padding:6px 3px; text-align:left;'>{canli_nokta}{logo_html}{yildiz}{takim_adi}</td>"
            f"<td style='padding:6px 3px; text-align:center; width:28px;'>{s['all']['played']}</td>"
            f"<td style='padding:6px 3px; text-align:center; width:34px;'>{av_str}</td>"
            f"<td style='padding:6px 3px; text-align:center; width:32px;'><b>{s['points']}</b></td>"
            f"</tr>"
        )

    st.markdown(
        f"<table style='width:100%; border-collapse:collapse; font-size:13px;'>"
        f"<thead>"
        f"<tr style='border-bottom: 2px solid rgba(255,255,255,0.16); font-size:11px; opacity:0.8;'>"
        f"<th style='padding:5px 3px; text-align:center;'>#</th>"
        f"<th style='padding:5px 3px; text-align:left;'>Takım</th>"
        f"<th style='padding:5px 3px; text-align:center;'>O</th>"
        f"<th style='padding:5px 3px; text-align:center;'>Av</th>"
        f"<th style='padding:5px 3px; text-align:center;'>P</th>"
        f"</tr>"
        f"</thead>"
        f"<tbody>{satirlar}</tbody>"
        f"</table>",
        unsafe_allow_html=True,
    )


def detaylari_ciz(mac, favoriler_list):
    if mac.get("stadyum"):
        st.caption(f"🏟️ {mac['stadyum']}")

    with st.spinner("Maç detayları yükleniyor..."):
        olaylar, istatistikler, kadrolar = mac_detaylarini_getir(mac["slug"], mac["id"])

    tab_olay, tab_ist, tab_kadro, tab_puan = st.tabs([
        "⏱️ Olaylar", "📊 İstatistik", "📋 Kadro", "🏆 Canlı Puan"
    ])

    # --- 1. OLAYLAR (DAKİKA DAKİKA) ---
    with tab_olay:
        gosterilen_olay = False
        for ev in olaylar:
            dk_str = (ev.get("clock") or {}).get("displayValue") or ""
            takim = (ev.get("team") or {}).get("displayName", "")
            tip = ((ev.get("type") or {}).get("text") or "").lower()
            katilimcilar = [
                p.get("athlete", {}).get("displayName", "")
                for p in ev.get("participants", [])
                if p.get("athlete")
            ]
            oyuncu = katilimcilar[0] if katilimcilar else ""
            ikinci = katilimcilar[1] if len(katilimcilar) > 1 else ""

            if "own goal" in tip:
                metin = f"⚽ <b>{oyuncu}</b> <i>(Kendi Kalesine)</i>"
            elif ("penalty" in tip and "goal" in tip) or "penalty - scored" in tip:
                metin = f"⚽ <b>{oyuncu}</b> <i>(Penaltı)</i>"
            elif "goal" in tip:
                asist_ek = f" <i>(Asist: {ikinci})</i>" if ikinci else ""
                metin = f"⚽ <b>{oyuncu}</b>{asist_ek}"
            elif "red card" in tip:
                metin = f"🟥 <b>{oyuncu}</b>"
            elif "yellow card" in tip:
                metin = f"🟨 <b>{oyuncu}</b>"
            elif "substitution" in tip:
                metin = f"🔄 ⬆️ <b>{oyuncu}</b> / ⬇️ {ikinci}" if ikinci else f"🔄 <b>{oyuncu}</b>"
            else:
                continue

            gosterilen_olay = True
            ev_mi = takim == mac["ev"]
            hiza = "left" if ev_mi else "right"
            st.markdown(
                f"<div style='display:flex; justify-content:{'flex-start' if ev_mi else 'flex-end'}; margin:5px 0;'>"
                f"<div style='text-align:{hiza}; font-size:12.5px; background:rgba(255,255,255,0.06); padding:5px 9px; border-radius:8px; max-width:88%; color:#ffffff;'>"
                f"<span style='color:#ff4b4b; font-weight:700;'>{dk_str}</span> · <span style='opacity:0.7; font-size:11px;'>{takim}</span><br>"
                f"{metin}"
                f"</div></div>",
                unsafe_allow_html=True,
            )

        if not gosterilen_olay:
            st.info("Henüz gol, kart veya değişiklik yok.")

    # --- 2. İSTATİSTİKLER ---
    with tab_ist:
        if len(istatistikler) < 2:
            st.info("Maç istatistikleri henüz oluşmadı.")
        else:
            ev_blok = next((t for t in istatistikler if t.get("homeAway") == "home"), istatistikler[0])
            dep_blok = next((t for t in istatistikler if t.get("homeAway") == "away"), istatistikler[1])

            ev_stats = {s["name"]: s.get("displayValue") for s in ev_blok.get("statistics", [])}
            dep_stats = {s["name"]: s.get("displayValue") for s in dep_blok.get("statistics", [])}

            gosterilecekler = [
                ("possessionPct", "Topla Oynama (%)", "%"),
                ("totalShots", "Toplam Şut", ""),
                ("shotsOnTarget", "İsabetli Şut", ""),
                ("wonCorners", "Korner", ""),
                ("foulsCommitted", "Faul", ""),
                ("offsides", "Ofsayt", ""),
                ("yellowCards", "Sarı Kart", ""),
                ("redCards", "Kırmızı Kart", ""),
            ]

            satir_var = False
            for api_ad, tr_ad, ek in gosterilecekler:
                v1 = ev_stats.get(api_ad)
                v2 = dep_stats.get(api_ad)
                if v1 is None and v2 is None:
                    continue
                satir_var = True
                v1_str = f"{v1}{ek}" if v1 is not None else "0"
                v2_str = f"{v2}{ek}" if v2 is not None else "0"
                st.markdown(
                    f"<div style='display:flex; justify-content:space-between; align-items:center; padding:5px 4px; border-bottom:1px solid rgba(255,255,255,0.08); font-size:12.5px; color:#ffffff;'>"
                    f"<b style='width:25%; text-align:left;'>{v1_str}</b>"
                    f"<span style='width:50%; text-align:center; opacity:0.85;'>{tr_ad}</span>"
                    f"<b style='width:25%; text-align:right;'>{v2_str}</b>"
                    f"</div>",
                    unsafe_allow_html=True,
                )
            if not satir_var:
                st.info("Maç istatistikleri henüz oluşmadı.")

    # --- 3. KADROLAR ---
    with tab_kadro:
        if not kadrolar:
            st.info("Kadro bilgisi henüz açıklanmadı (genelde maçtan 45-60 dk önce düşer).")
        else:
            c1, c2 = st.columns(2)
            for col, takim in zip([c1, c2], kadrolar):
                with col:
                    t_bilgi = takim.get("team", {})
                    logo = t_bilgi.get("logo", "")
                    logo_html = f"<img src='{logo}' width='20' style='vertical-align:middle; margin-right:5px;'>" if logo else ""
                    st.markdown(f"{logo_html}<b>{t_bilgi.get('displayName', '')}</b>", unsafe_allow_html=True)
                    if takim.get("formation"):
                        st.caption(f"Diziliş: {takim['formation']}")

                    oyuncular_list = takim.get("roster", [])
                    ilk11 = [p for p in oyuncular_list if p.get("starter")]
                    yedekler = [p for p in oyuncular_list if not p.get("starter")]

                    if ilk11:
                        st.markdown("*İlk 11:*")
                        for p in ilk11:
                            no = p.get("jersey", "-")
                            ad = (p.get("athlete") or {}).get("displayName", "")
                            st.write(f"`{no}` {ad}")
                    if yedekler:
                        with st.expander("Yedekler"):
                            for p in yedekler:
                                no = p.get("jersey", "-")
                                ad = (p.get("athlete") or {}).get("displayName", "")
                                st.write(f"`{no}` {ad}")

    # --- 4. CANLI PUAN DURUMU ---
    with tab_puan:
        canli_tablo, p_hata = canli_puan_durumu_hesapla(mac["slug"])
        if p_hata:
            st.error(p_hata)
        elif not canli_tablo:
            st.info("Bu lig için puan durumu bulunamadı.")
        else:
            puan_tablosu_ciz(
                canli_tablo,
                mac["slug"],
                favoriler_list,
                vurgulu_takimlar=[mac["ev"], mac["deplasman"]],
            )


def mac_satiri_html(
    ev, ev_logo, dep, dep_logo, skor, alt_yazi, favoriler,
    durum="pre", ev_sira=None, dep_sira=None, tarih_iso=None
):
    ev_fav = ev in favoriler
    dep_fav = dep in favoriler
    t_ek = f"&t={tarih_iso}" if tarih_iso else ""

    ev_yildiz_html = (
        f"<a class='{'fav-star' if ev_fav else 'fav-star-empty'}' href='?fav={quote(ev)}{t_ek}' target='_self'>"
        f"{'⭐' if ev_fav else '☆'}</a>"
    )
    dep_yildiz_html = (
        f"<a class='{'fav-star' if dep_fav else 'fav-star-empty'}' href='?fav={quote(dep)}{t_ek}' target='_self'>"
        f"{'⭐' if dep_fav else '☆'}</a>"
    )

    ev_sira_html = f"<span style='font-size:10px; color:#9ca3af; font-weight:500; margin-right:3px;'>({ev_sira}.)</span>" if ev_sira else ""
    dep_sira_html = f"<span style='font-size:10px; color:#9ca3af; font-weight:500; margin-left:3px;'>({dep_sira}.)</span>" if dep_sira else ""
    ev_img = f"<img src='{ev_logo}' width='19' height='19' style='object-fit:contain;'>" if ev_logo else ""
    dep_img = f"<img src='{dep_logo}' width='19' height='19' style='object-fit:contain;'>" if dep_logo else ""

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

    return (
        f"<div style='display:flex; align-items:center; justify-content:space-between; padding:1px 2px 1px 6px; border-left:3px solid {serit_renk}; border-radius:4px;'>"
        f"<div style='flex:1; display:flex; align-items:center; justify-content:flex-end; gap:4px; text-align:right; min-width:0;'>"
        f"{ev_yildiz_html}"
        f"<span style='font-weight:600; font-size:12px; color:#ffffff; line-height:1.15;'>{ev_sira_html}{ev}</span>"
        f"{ev_img}"
        f"</div>"
        f"<div style='min-width:58px; text-align:center; padding:0 3px;'>"
        f"<div style='font-weight:700; font-size:13.5px; color:{skor_renk}; line-height:1.1;'>{skor}</div>"
        f"<div>{rozet_html}</div>"
        f"</div>"
        f"<div style='flex:1; display:flex; align-items:center; justify-content:flex-start; gap:4px; text-align:left; min-width:0;'>"
        f"{dep_img}"
        f"<span style='font-weight:600; font-size:12px; color:#ffffff; line-height:1.15;'>{dep}{dep_sira_html}</span>"
        f"{dep_yildiz_html}"
        f"</div>"
        f"</div>"
    )


def mac_karti_ciz(mac, favoriler, siralama_map=None, tarih_iso=None):
    with st.container(border=True):
        lig_siralamasi = (siralama_map or {}).get(mac["lig"], {})
        ev_sira = lig_siralamasi.get(mac["ev"])
        dep_sira = lig_siralamasi.get(mac["deplasman"])

        # 1. Satır: Takımlar, sıralamalar, skor ve satır içi tıklanabilir yıldızlar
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
                ev_sira=ev_sira,
                dep_sira=dep_sira,
                tarih_iso=tarih_iso,
            ),
            unsafe_allow_html=True,
        )

        # 2. Satır: Maç detayları butonu
        acik_maclar = st.session_state.setdefault("acik_maclar", set())
        if mac["id"] in acik_maclar:
            if st.button("Detayları Gizle", key=f"kapat_{mac['id']}", use_container_width=True):
                acik_maclar.remove(mac["id"])
                st.rerun()
            detaylari_ciz(mac, favoriler)
        else:
            if st.button("📊 Maç Detayları", key=f"detay_{mac['id']}", use_container_width=True):
                acik_maclar.add(mac["id"])
                st.rerun()


# --- ANA UYGULAMA ---
if "favoriler" not in st.session_state:
    st.session_state["favoriler"] = favorileri_yukle()
if "secilen_tarih" not in st.session_state:
    st.session_state["secilen_tarih"] = date.today()
if "arama_acik" not in st.session_state:
    st.session_state["arama_acik"] = False
if "secilen_takim" not in st.session_state:
    st.session_state["secilen_takim"] = None

favoriler = st.session_state["favoriler"]

# Üst Başlık ve Sağ Üst Arama Butonu
baslik_col, ara_col = st.columns([5, 1])
with baslik_col:
    st.markdown("<h1 style='margin:0; font-size:26px;'>🏆 Maç & F1 Takip</h1>", unsafe_allow_html=True)
with ara_col:
    if st.button("🔍", key="arama_toggle", use_container_width=True, help="Takım veya Oyuncu Ara"):
        st.session_state["arama_acik"] = not st.session_state["arama_acik"]
        if not st.session_state["arama_acik"]:
            st.session_state["secilen_takim"] = None
        st.rerun()

# --- ARAMA PANELİ & TAKIM PROFİLİ ---
if st.session_state["secilen_takim"]:
    takim_profilini_ciz(st.session_state["secilen_takim"], favoriler["futbol"])
    st.stop()

if st.session_state["arama_acik"]:
    with st.container(border=True):
        sorgu = st.text_input(
            "Takım veya oyuncu ara",
            placeholder="Örn: Fenerbahçe, Barcelona, Arda Güler...",
            label_visibility="collapsed",
        )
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
                        foto_html = f"<img src='{o['foto']}' width='24' height='24' style='border-radius:50%; object-fit:cover; vertical-align:middle; margin-right:6px;'>" if o["foto"] else "👤 "
                        st.markdown(
                            f"<div style='padding:5px 8px; margin:3px 0; background:rgba(255,255,255,0.05); border-radius:7px; font-size:12.5px;'>{foto_html}<b>{o['ad']}</b> <span style='opacity:0.7;'>— {o['alt']}</span></div>",
                            unsafe_allow_html=True,
                        )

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

            # O gün maçı olan liglerin puan sıralamasını paralel olarak hazırla
            aktif_ligler = tuple(sorted({m["lig"] for m in gunun_maclari}))
            siralama_map = coklu_siralama_haritasi_getir(aktif_ligler)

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
                                tarih_iso=tarih_iso,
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
