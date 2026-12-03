import copy
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import requests
import streamlit as st
from config import ESPN_BASE, ESPN_SEARCH_URL, LIGLER, TR_TZ

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "Mozilla/5.0"})

SLUG_TR = {
    "tur.1": "Süper Lig",
    "tur.cup": "Türkiye Kupası",
    "eng.1": "Premier Lig",
    "eng.fa": "FA Cup",
    "eng.league_cup": "EFL Cup",
    "esp.1": "La Liga",
    "esp.copa_del_rey": "Copa del Rey",
    "ita.1": "Serie A",
    "ita.coppa_italia": "Coppa Italia",
    "ger.1": "Bundesliga",
    "fra.1": "Ligue 1",
    "uefa.champions": "Şampiyonlar Ligi",
    "uefa.europa": "Avrupa Ligi",
    "uefa.europa.conf": "Konferans Ligi",
}


@st.cache_data(ttl=600)
def _espn_arama_ham(sorgu):
    r = SESSION.get(ESPN_SEARCH_URL, params={"query": sorgu, "limit": 12}, timeout=12)
    r.raise_for_status()
    veri = r.json()
    takimlar, oyuncular = [], []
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
    return takimlar, oyuncular


def espn_arama_yap(sorgu):
    try:
        return _espn_arama_ham(sorgu)
    except Exception:
        return [], []


def _kadro_ayikla(ham):
    if not ham:
        return []
    if isinstance(ham[0], dict) and "items" in ham[0]:
        liste = []
        for grup in ham:
            liste.extend(grup.get("items", []))
        return liste
    return ham
@st.cache_data(ttl=600)
def takim_profili_getir(takim_id):
    def _bilgi():
        try:
            r = SESSION.get(f"{ESPN_BASE}/site/v2/sports/soccer/all/teams/{takim_id}", timeout=12)
            r.raise_for_status()
            return r.json().get("team", {})
        except Exception:
            return {}

    def _fikstur(gelecek=False):
        try:
            params = {"fixture": "true"} if gelecek else None
            r = SESSION.get(f"{ESPN_BASE}/site/v2/sports/soccer/all/teams/{takim_id}/schedule", params=params, timeout=12)
            r.raise_for_status()
            return r.json().get("events", [])
        except Exception:
            return []

    with ThreadPoolExecutor(max_workers=3) as executor:
        f_b = executor.submit(_bilgi)
        f_gec = executor.submit(_fikstur, False)
        f_gel = executor.submit(_fikstur, True)
        bilgi, gecmis, gelecek = f_b.result(), f_gec.result(), f_gel.result()

    birlesik = {ev.get("id"): ev for ev in (gecmis + gelecek) if ev.get("id")}
    fikstur_listesi = list(birlesik.values())

    # Sadece takımın kendi ligi ve fikstüründe gerçekten maçı olan turnuvaları ekle
    lig_harita = {}
    def_lig = bilgi.get("defaultLeague") or {}
    if def_lig.get("slug"):
        sl = def_lig["slug"]
        lig_harita[sl] = SLUG_TR.get(sl, def_lig.get("name") or sl)

    for ev in fikstur_listesi:
        lg = ev.get("league") or {}
        sl = lg.get("slug") or ""
        ad_ham = (lg.get("name") or (ev.get("seasonType") or {}).get("name") or "").lower()

        if not sl:
            if "champions league" in ad_ham:
                sl = "uefa.champions"
            elif "europa league" in ad_ham:
                sl = "uefa.europa"
            elif "conference league" in ad_ham:
                sl = "uefa.europa.conf"

        if sl and sl not in lig_harita:
            lig_harita[sl] = SLUG_TR.get(sl, lg.get("name") or sl)

    def _kadro_cek(sl, ad):
        try:
            r = SESSION.get(f"{ESPN_BASE}/site/v2/sports/soccer/{sl}/teams/{takim_id}/roster", timeout=10)
            r.raise_for_status()
            liste = _kadro_ayikla(r.json().get("athletes", []))
            return (ad, liste) if liste else (None, None)
        except Exception:
            return None, None

    kadrolar_dict = {}
    with ThreadPoolExecutor(max_workers=max(1, len(lig_harita))) as executor:
        futures = [executor.submit(_kadro_cek, sl, ad) for sl, ad in lig_harita.items()]
        for future in futures:
            ad, liste = future.result()
            if ad and liste:
                kadrolar_dict[ad] = liste

    return bilgi, fikstur_listesi, kadrolar_dict
@st.cache_data(ttl=600)
def takim_profili_getir(takim_id):
    def _bilgi():
        try:
            r = SESSION.get(f"{ESPN_BASE}/site/v2/sports/soccer/all/teams/{takim_id}", timeout=12)
            r.raise_for_status()
            return r.json().get("team", {})
        except Exception:
            return {}

    def _fikstur(gelecek=False):
        try:
            params = {"fixture": "true"} if gelecek else None
            r = SESSION.get(f"{ESPN_BASE}/site/v2/sports/soccer/all/teams/{takim_id}/schedule", params=params, timeout=12)
            r.raise_for_status()
            return r.json().get("events", [])
        except Exception:
            return []

    with ThreadPoolExecutor(max_workers=3) as executor:
        f_b = executor.submit(_bilgi)
        f_gec = executor.submit(_fikstur, False)
        f_gel = executor.submit(_fikstur, True)
        bilgi, gecmis, gelecek = f_b.result(), f_gec.result(), f_gel.result()

    birlesik = {ev.get("id"): ev for ev in (gecmis + gelecek) if ev.get("id")}
    fikstur_listesi = list(birlesik.values())

    # Takımın oynadığı tüm lig/kupa slug'larını topla
    lig_harita = {}
    def_lig = bilgi.get("defaultLeague") or {}
    if def_lig.get("slug"):
        sl = def_lig["slug"]
        lig_harita[sl] = SLUG_TR.get(sl, def_lig.get("name") or sl)

    for ev in fikstur_listesi:
        lg = ev.get("league") or {}
        sl = lg.get("slug") or ""
        if sl and sl not in lig_harita:
            lig_harita[sl] = SLUG_TR.get(sl, lg.get("name") or sl)

    # Avrupa kupaları fikstürde slug olmadan geldiyse yedek olarak kontrol et
    for sl in ("uefa.champions", "uefa.europa", "uefa.europa.conf"):
        if sl not in lig_harita:
            lig_harita[sl] = SLUG_TR[sl]

    def _kadro_cek(sl, ad):
        try:
            r = SESSION.get(f"{ESPN_BASE}/site/v2/sports/soccer/{sl}/teams/{takim_id}/roster", timeout=10)
            r.raise_for_status()
            liste = _kadro_ayikla(r.json().get("athletes", []))
            return (ad, liste) if liste else (None, None)
        except Exception:
            return None, None

    kadrolar_dict = {}
    with ThreadPoolExecutor(max_workers=max(1, len(lig_harita))) as executor:
        futures = [executor.submit(_kadro_cek, sl, ad) for sl, ad in lig_harita.items()]
        for future in futures:
            ad, liste = future.result()
            if ad and liste:
                kadrolar_dict[ad] = liste

    return bilgi, fikstur_listesi, kadrolar_dict


def _tek_lig_maclarini_getir(lig_adi, slug, tarih_str):
    lig_maclari = []
    try:
        r = SESSION.get(f"{ESPN_BASE}/site/v2/sports/soccer/{slug}/scoreboard", params={"dates": tarih_str}, timeout=12)
        r.raise_for_status()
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
            saat_bilgisi, skor, durum = dt_tr.strftime("%H:%M"), "vs", "pre"
        elif durum_api == "post":
            saat_bilgisi, skor, durum = "MS", f"{ev_sahibi.get('score', '0')} - {deplasman.get('score', '0')}", "post"
        else:
            if status_type.get("name") == "STATUS_HALFTIME" or (status_type.get("shortDetail") or "").upper() == "HT":
                saat_bilgisi = "İY"
            else:
                saat_bilgisi = comp["status"].get("displayClock") or "CANLI"
            skor, durum = f"{ev_sahibi.get('score', '0')} - {deplasman.get('score', '0')}", "live"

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
            "ev_id": str(ev_sahibi["team"].get("id", "")),
            "ev_logo": ev_sahibi["team"].get("logo", ""),
            "deplasman": deplasman["team"]["displayName"],
            "dep_id": str(deplasman["team"].get("id", "")),
            "dep_logo": deplasman["team"].get("logo", ""),
            "skor": skor,
            "stadyum": stadyum,
        })
    return lig_maclari


@st.cache_data(ttl=20)
def gunun_maclarini_getir(tarih_str):
    maclar = []
    with ThreadPoolExecutor(max_workers=len(LIGLER)) as executor:
        futures = [executor.submit(_tek_lig_maclarini_getir, ad, sl, tarih_str) for ad, sl in LIGLER.items()]
        for future in futures:
            try:
                maclar.extend(future.result())
            except Exception:
                continue
    return maclar, None


@st.cache_data(ttl=20)
def _mac_detaylari_ham(slug, event_id):
    r = SESSION.get(f"{ESPN_BASE}/site/v2/sports/soccer/{slug}/summary", params={"event": event_id}, timeout=15)
    r.raise_for_status()
    veri = r.json()
    return veri.get("keyEvents", []), veri.get("boxscore", {}).get("teams", []), veri.get("rosters", [])


def mac_detaylarini_getir(slug, event_id):
    try:
        return _mac_detaylari_ham(slug, event_id)
    except Exception:
        return [], [], []


@st.cache_data(ttl=3600)
def _lig_puan_durumu_ham(slug):
    r = SESSION.get(f"{ESPN_BASE}/v2/sports/soccer/{slug}/standings", timeout=15)
    r.raise_for_status()
    entries = r.json()["children"][0]["standings"]["entries"]
    sonuc = []
    for i, e in enumerate(entries, start=1):
        team = e.get("team", {})
        logos = team.get("logos", [])
        stats = {s["name"]: s.get("value") for s in e.get("stats", [])}
        sonuc.append({
            "rank": int(stats.get("rank") or i),
            "team": {
                "id": str(team.get("id", "")),
                "name": team.get("displayName", ""),
                "logo": logos[0]["href"] if logos else "",
            },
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
    return sonuc


def lig_puan_durumu_getir(slug):
    try:
        return _lig_puan_durumu_ham(slug), None
    except Exception as ex:
        return None, f"Puan durumu alınamadı: {ex}"


@st.cache_data(ttl=3600)
def coklu_siralama_haritasi_getir(lig_adlari_tuple):
    siralama_map = {}
    if not lig_adlari_tuple:
        return siralama_map
    with ThreadPoolExecutor(max_workers=len(lig_adlari_tuple)) as executor:
        future_map = {executor.submit(lig_puan_durumu_getir, LIGLER[ad]): ad for ad in lig_adlari_tuple}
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

    bugun_str = datetime.now(TR_TZ).date().strftime("%Y%m%d")
    bugun_maclar, _ = gunun_maclarini_getir(bugun_str)
    canli_var = False
    for m in (bugun_maclar or []):
        if m["slug"] != slug or m.get("durum") != "live":
            continue
        try:
            g1, g2 = [int(x.strip()) for x in m["skor"].split("-")]
        except Exception:
            continue

        ev_row, dep_row = takim_map.get(m["ev"]), takim_map.get(m["deplasman"])
        if ev_row and dep_row:
            canli_var = True
            ev_row["canli"] = dep_row["canli"] = True
            ev_row["all"]["played"] += 1
            dep_row["all"]["played"] += 1
            ev_row["goalsDiff"] += (g1 - g2)
            dep_row["goalsDiff"] += (g2 - g1)
            if g1 > g2:
                ev_row["points"] += 3
                ev_row["all"]["win"] += 1
                dep_row["all"]["lose"] += 1
            elif g2 > g1:
                dep_row["points"] += 3
                dep_row["all"]["win"] += 1
                ev_row["all"]["lose"] += 1
            else:
                ev_row["points"] += 1
                dep_row["points"] += 1
                ev_row["all"]["draw"] += 1
                dep_row["all"]["draw"] += 1

    if canli_var:
        tablo.sort(key=lambda x: (-x["points"], -x["goalsDiff"], x["eski_sira"]))
        for idx, s in enumerate(tablo, start=1):
            s["rank"] = idx
    return tablo, None


@st.cache_data(ttl=3600)
def _eleme_turlari_ham(slug, sezon):
    bahar_yili = sezon + 1
    tarih_araligi = f"{bahar_yili}0201-{bahar_yili}0605"
    r = SESSION.get(
        f"{ESPN_BASE}/site/v2/sports/soccer/{slug}/scoreboard",
        params={"dates": tarih_araligi, "limit": 200},
        timeout=15,
    )
    r.raise_for_status()
    events = r.json().get("events", [])
    turlar = {}
    tur_map = {
        "knockout-phase-play-offs": "Play-off Turu",
        "round-of-16": "Son 16 Turu",
        "quarterfinals": "Çeyrek Final",
        "semifinals": "Yarı Final",
        "final": "🏆 Final",
    }
    for ev in events:
        comp = ev["competitions"][0]
        tur_adi = ev.get("season", {}).get("slug", "")
        notes = comp.get("notes", [])
        if notes and notes[0].get("headline"):
            tur_adi = notes[0]["headline"]
        elif not tur_adi:
            tur_adi = "Eleme Turu"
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
            skor, zaman, durum = "vs", dt_tr.strftime("%d.%m %H:%M"), "pre"
        elif durum_api == "post":
            skor, zaman, durum = f"{ev_sahibi.get('score', '0')} - {deplasman.get('score', '0')}", f"MS ({dt_tr.strftime('%d.%m')})", "post"
        else:
            skor, durum = f"{ev_sahibi.get('score', '0')} - {deplasman.get('score', '0')}", "live"
            zaman = "İY" if status_type.get("name") == "STATUS_HALFTIME" else (comp["status"].get("displayClock") or "CANLI")

        turlar.setdefault(tur_baslik, []).append({
            "ev": ev_sahibi["team"]["displayName"],
            "ev_logo": ev_sahibi["team"].get("logo", ""),
            "deplasman": deplasman["team"]["displayName"],
            "dep_logo": deplasman["team"].get("logo", ""),
            "skor": skor,
            "zaman": zaman,
            "durum": durum,
        })
    return turlar


def eleme_turlarini_getir(slug, sezon):
    try:
        return _eleme_turlari_ham(slug, sezon), None
    except Exception as ex:
        return {}, f"Eleme turları alınamadı: {ex}"


@st.cache_data(ttl=86400)
def _tum_takimlar_ham():
    def _lig_takimlari(lig_adi, slug):
        liste = []
        r = SESSION.get(
            f"{ESPN_BASE}/site/v2/sports/soccer/{slug}/teams",
            params={"limit": 100},
            timeout=12,
        )
        r.raise_for_status()
        takimlar = r.json()["sports"][0]["leagues"][0]["teams"]
        for item in takimlar:
            t = item.get("team", {})
            t_id = t.get("id")
            if not t_id:
                continue
            logos = t.get("logos", [])
            liste.append({
                "id": str(t_id),
                "ad": t.get("displayName", ""),
                "alt": lig_adi,
                "logo": logos[0]["href"] if logos else "",
            })
        return liste

    birlesik = {}
    with ThreadPoolExecutor(max_workers=len(LIGLER)) as executor:
        futures = [executor.submit(_lig_takimlari, ad, sl) for ad, sl in LIGLER.items()]
        for future in futures:
            try:
                for t in future.result():
                    if t["id"] not in birlesik:
                        birlesik[t["id"]] = t
            except Exception:
                continue

    if not birlesik:
        raise ValueError("Takım listesi boş döndü")
    return sorted(birlesik.values(), key=lambda x: x["ad"].lower())


def tum_takimlari_getir():
    try:
        return _tum_takimlar_ham()
    except Exception:
        return []


@st.cache_data(ttl=3600)
def _lig_kralliklari_ham(slug):
    r = SESSION.get(f"{ESPN_BASE}/site/v2/sports/soccer/{slug}/teams", params={"limit": 50}, timeout=12)
    r.raise_for_status()
    takimlar = r.json()["sports"][0]["leagues"][0]["teams"]

    def _kadro_cek(item):
        t = item.get("team", {})
        t_id = str(t.get("id", ""))
        if not t_id:
            return []
        t_ad = t.get("displayName", "")
        logos = t.get("logos", [])
        logo = logos[0]["href"] if logos else ""
        try:
            rr = SESSION.get(f"{ESPN_BASE}/site/v2/sports/soccer/{slug}/teams/{t_id}/roster", timeout=10)
            rr.raise_for_status()
            oyuncular = _kadro_ayikla(rr.json().get("athletes", []))
        except Exception:
            return []

        sonuc = []
        for p in oyuncular:
            stat_map = {
                st_item.get("name"): st_item.get("value", 0)
                for cat in (p.get("statistics") or {}).get("splits", {}).get("categories", [])
                for st_item in cat.get("stats", [])
            }
            gol = int(stat_map.get("totalGoals") or 0)
            asist = int(stat_map.get("goalAssists") or 0)
            if gol > 0 or asist > 0:
                sonuc.append({
                    "oyuncu": p.get("displayName", "-"),
                    "takim": t_ad,
                    "takim_id": t_id,
                    "logo": logo,
                    "gol": gol,
                    "asist": asist,
                })
        return sonuc

    tum_oyuncular = []
    with ThreadPoolExecutor(max_workers=10) as executor:
        for liste in executor.map(_kadro_cek, takimlar):
            tum_oyuncular.extend(liste)

    goller = [
        {**x, "deger": str(x["gol"])}
        for x in sorted([x for x in tum_oyuncular if x["gol"] > 0], key=lambda x: (-x["gol"], -x["asist"]))[:15]
    ]
    asistler = [
        {**x, "deger": str(x["asist"])}
        for x in sorted([x for x in tum_oyuncular if x["asist"] > 0], key=lambda x: (-x["asist"], -x["gol"]))[:15]
    ]

    return goller, asistler


def lig_kralliklari_getir(slug):
    try:
        return _lig_kralliklari_ham(slug), None
    except Exception as ex:
        return ([], []), f"Gol/Asist krallığı alınamadı: {ex}"
