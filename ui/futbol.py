from datetime import datetime, timezone
import streamlit as st
from config import TR_TZ, favorileri_kaydet
from api.espn import (
    SLUG_TR,
    canli_puan_durumu_hesapla,
    mac_detaylarini_getir,
    takim_kadro_getir,
    takim_profili_getir,
)


def _oyuncu_istatistik_al(p):
    if "_ozet" in p:
        return p["_ozet"]
    stat_map = {
        st_item.get("name"): st_item.get("value", 0)
        for cat in (p.get("statistics") or {}).get("splits", {}).get("categories", [])
        for st_item in cat.get("stats", [])
    }
    return {
        "appearances": int(stat_map.get("appearances") or 0),
        "totalGoals": int(stat_map.get("totalGoals") or 0),
        "goalAssists": int(stat_map.get("goalAssists") or 0),
        "yellowCards": int(stat_map.get("yellowCards") or 0),
        "redCards": int(stat_map.get("redCards") or 0),
    }


def _tum_kadrolari_birlestir(kadrolar_dict):
    birlesik = {}
    for liste in kadrolar_dict.values():
        for p in liste:
            anahtar = str(p.get("id") or p.get("displayName") or "")
            if not anahtar:
                continue
            ozet = _oyuncu_istatistik_al(p)
            if anahtar not in birlesik:
                birlesik[anahtar] = {
                    "id": p.get("id"),
                    "displayName": p.get("displayName", "-"),
                    "jersey": p.get("jersey", ""),
                    "position": p.get("position") or {},
                    "_ozet": dict(ozet),
                }
            else:
                mevcut = birlesik[anahtar]
                if not mevcut.get("jersey") and p.get("jersey"):
                    mevcut["jersey"] = p.get("jersey")
                for k in ozet:
                    mevcut["_ozet"][k] += ozet[k]
    return list(birlesik.values())


def kadro_tablosu_ciz(kadro):
    mevkiler = {"🧤 Kaleciler": [], "🛡️ Defans": [], "🎯 Orta Saha": [], "⚽ Forvet": []}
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
            ozet = _oyuncu_istatistik_al(p)
            satirlar += (
                f"<tr>"
                f"<td class='sol'>{no_ek}{ad}</td>"
                f"<td class='orta' style='width:28px;'>{ozet['appearances']}</td>"
                f"<td class='orta' style='width:28px;'><b>{ozet['totalGoals']}</b></td>"
                f"<td class='orta' style='width:28px;'>{ozet['goalAssists']}</td>"
                f"<td class='orta' style='width:26px; color:#facc15;'>{ozet['yellowCards']}</td>"
                f"<td class='orta' style='width:26px; color:#ff4b4b;'>{ozet['redCards']}</td>"
                f"</tr>"
            )
        st.markdown(
            f"<table class='veri-tablo' style='font-size:12px; margin-bottom:12px;'>"
            f"<thead><tr>"
            f"<th class='sol'>Oyuncu</th><th class='orta'>M</th>"
            f"<th class='orta'>⚽</th><th class='orta'>🎯</th>"
            f"<th class='orta'>🟨</th><th class='orta'>🟥</th>"
            f"</tr></thead><tbody>{satirlar}</tbody></table>",
            unsafe_allow_html=True,
        )


def mac_satiri_html(ev, ev_logo, dep, dep_logo, skor, alt_yazi, favoriler, durum="pre", ev_sira=None, dep_sira=None):
    ev_yildiz = "⭐ " if ev in favoriler else ""
    dep_yildiz = " ⭐" if dep in favoriler else ""
    ev_sira_h = f"<span class='sira-etiket' style='margin-right:3px;'>({ev_sira}.)</span>" if ev_sira else ""
    dep_sira_h = f"<span class='sira-etiket' style='margin-left:3px;'>({dep_sira}.)</span>" if dep_sira else ""
    ev_img = f"<img src='{ev_logo}' width='19' height='19' style='object-fit:contain;'>" if ev_logo else ""
    dep_img = f"<img src='{dep_logo}' width='19' height='19' style='object-fit:contain;'>" if dep_logo else ""

    if durum == "live":
        serit, skor_r, rozet = "#ff4b4b", "#ff4b4b", f"<span class='durum-rozet rozet-live'><span class='live-dot'></span>{alt_yazi}</span>"
    elif durum == "post":
        serit, skor_r, rozet = "#666666", "#ffffff", f"<span class='durum-rozet rozet-post'>{alt_yazi}</span>"
    else:
        serit, skor_r, rozet = "#3498db", "#d1d5db", f"<span class='durum-rozet rozet-pre'>{alt_yazi}</span>"

    return (
        f"<div class='mac-satir' style='border-left:3px solid {serit};'>"
        f"<div class='mac-takim mac-ev'>"
        f"<span class='mac-ad'>{ev_yildiz}{ev_sira_h}{ev}</span>{ev_img}</div>"
        f"<div class='mac-orta'>"
        f"<div class='mac-skor' style='color:{skor_r};'>{skor}</div><div>{rozet}</div></div>"
        f"<div class='mac-takim mac-dep'>"
        f"{dep_img}<span class='mac-ad'>{dep}{dep_sira_h}{dep_yildiz}</span></div></div>"
    )


def puan_tablosu_ciz(puan_listesi, slug, favoriler_list, vurgulu_takimlar=None):
    avrupa_kupasi = slug in ("uefa.champions", "uefa.europa")
    if avrupa_kupasi:
        st.caption("🟢 İlk 8: Son 16  |  🔵 9–24: Play-off  |  🔴 25–36: Elendi")

    vurgulu = set(vurgulu_takimlar or [])
    key_onek = "v" if vurgulu_takimlar else "n"

    with st.container(key=f"puan_kapsayici_{slug}_{key_onek}"):
        with st.container(key=f"puan_baslik_{slug}_{key_onek}"):
            h1, h2, h3, h4, h5, h6 = st.columns([1, 1, 5, 1, 1, 1], vertical_alignment="center")
            h1.markdown("<div class='pt-baslik orta'>#</div>", unsafe_allow_html=True)
            h2.markdown("", unsafe_allow_html=True)
            h3.markdown("<div class='pt-baslik sol'>Takım</div>", unsafe_allow_html=True)
            h4.markdown("<div class='pt-baslik orta'>O</div>", unsafe_allow_html=True)
            h5.markdown("<div class='pt-baslik orta'>Av</div>", unsafe_allow_html=True)
            h6.markdown("<div class='pt-baslik orta'>P</div>", unsafe_allow_html=True)

        for s in puan_listesi:
            sira = s["rank"]
            takim_adi = s["team"]["name"]
            takim_id = s["team"].get("id", "")
            logo = s["team"].get("logo", "")
            yildiz = "⭐ " if takim_adi in favoriler_list else ""
            av = s["goalsDiff"]
            av_str = f"+{av}" if av > 0 else str(av)
            eski = s.get("eski_sira", sira)
            ok = " 🔼" if sira < eski else (" 🔽" if sira > eski else "")
            canli_nokta = "<span class='live-dot'></span>" if s.get("canli") else ""
            logo_h = f"<img src='{logo}' width='18' height='18' style='object-fit:contain; display:block; margin:auto;'>" if logo else ""

            renk_sinif = ""
            if avrupa_kupasi:
                renk_sinif = "_yesil" if sira <= 8 else ("_mavi" if sira <= 24 else "_kirmizi")
            vurgu_sinif = "_vurgu" if takim_adi in vurgulu else ""

            with st.container(key=f"puan_satir_{slug}_{key_onek}_{sira}{renk_sinif}{vurgu_sinif}"):
                c1, c2, c3, c4, c5, c6 = st.columns([1, 1, 5, 1, 1, 1], vertical_alignment="center")
                c1.markdown(f"<div class='pt-hucre orta'><b>{sira}</b>{ok}</div>", unsafe_allow_html=True)
                c2.markdown(f"{canli_nokta}{logo_h}", unsafe_allow_html=True)
                with c3:
                    if takim_id:
                        if st.button(f"{yildiz}{takim_adi}", key=f"pt_btn_{slug}_{key_onek}_{sira}_{takim_id}", type="tertiary"):
                            st.session_state["secilen_takim"] = {
                                "id": takim_id,
                                "ad": takim_adi,
                                "logo": logo,
                            }
                            st.query_params["takim"] = str(takim_id)
                            st.query_params["takim_ad"] = takim_adi
                            st.rerun()
                    else:
                        st.markdown(f"<div class='pt-hucre sol'>{yildiz}{takim_adi}</div>", unsafe_allow_html=True)
                c4.markdown(f"<div class='pt-hucre orta'>{s['all']['played']}</div>", unsafe_allow_html=True)
                c5.markdown(f"<div class='pt-hucre orta'>{av_str}</div>", unsafe_allow_html=True)
                c6.markdown(f"<div class='pt-hucre orta'><b>{s['points']}</b></div>", unsafe_allow_html=True)


def krallik_tablosu_ciz(liste, baslik_ikon="⚽"):
    if not liste:
        st.info("Bu lig için henüz istatistik verisi bulunamadı.")
        return

    satirlar = ""
    for i, item in enumerate(liste, start=1):
        logo_h = f"<img src='{item['logo']}' width='16' height='16' style='object-fit:contain; vertical-align:middle; margin-right:4px;'>" if item.get("logo") else ""
        takim_ad = item.get("takim", "")
        satirlar += (
            f"<tr>"
            f"<td class='orta' style='width:30px;'><b>{i}</b></td>"
            f"<td class='sol'><b>{item['oyuncu']}</b><br><span style='font-size:11px; opacity:0.72;'>{logo_h}{takim_ad}</span></td>"
            f"<td class='orta' style='width:42px;'><b>{item['deger']}</b></td>"
            f"</tr>"
        )
    st.markdown(
        f"<table class='veri-tablo'><thead><tr>"
        f"<th class='orta'>#</th><th class='sol'>Oyuncu / Takım</th>"
        f"<th class='orta'>{baslik_ikon}</th>"
        f"</tr></thead><tbody>{satirlar}</tbody></table>",
        unsafe_allow_html=True,
    )


def _fikstur_karti_ciz(ev, favoriler_list):
    comp = ev.get("competitions", [{}])[0]
    competitors = comp.get("competitors", [])
    if len(competitors) < 2:
        return
    ev_s = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0])
    dep_s = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1])
    ev_l = (ev_s.get("team", {}).get("logos") or [{}])[0].get("href", "") or ev_s.get("team", {}).get("logo", "")
    dep_l = (dep_s.get("team", {}).get("logos") or [{}])[0].get("href", "") or dep_s.get("team", {}).get("logo", "")
    status_type = comp.get("status", {}).get("type", {})
    durum_api = status_type.get("state", "pre")
    dt_tr = datetime.strptime(ev["date"][:16], "%Y-%m-%dT%H:%M").replace(tzinfo=timezone.utc).astimezone(TR_TZ)

    lg = ev.get("league") or {}
    lg_slug = lg.get("slug") or ""
    turnuva_adi = SLUG_TR.get(lg_slug) or lg.get("name") or (ev.get("seasonType") or {}).get("name") or ""

    def _skor(c):
        sc = c.get("score")
        return sc.get("displayValue", "0") if isinstance(sc, dict) else (str(sc) if sc is not None else "0")

    if durum_api == "pre":
        skor, alt_yazi, durum = "vs", dt_tr.strftime("%d.%m.%Y %H:%M"), "pre"
    elif durum_api == "post":
        skor, alt_yazi, durum = f"{_skor(ev_s)} - {_skor(dep_s)}", f"MS ({dt_tr.strftime('%d.%m')})", "post"
    else:
        skor, durum = f"{_skor(ev_s)} - {_skor(dep_s)}", "live"
        alt_yazi = "İY" if status_type.get("name") == "STATUS_HALFTIME" else (comp["status"].get("displayClock") or "CANLI")

    with st.container(border=True):
        if turnuva_adi:
            st.markdown(f"<div style='font-size:10.5px; opacity:0.65; margin-bottom:3px; font-weight:600;'>🏆 {turnuva_adi}</div>", unsafe_allow_html=True)
        st.markdown(
            mac_satiri_html(
                ev_s.get("team", {}).get("displayName", ""), ev_l,
                dep_s.get("team", {}).get("displayName", ""), dep_l,
                skor, alt_yazi, favoriler_list, durum=durum,
            ),
            unsafe_allow_html=True,
        )


def takim_profilini_ciz(takim_secim, favoriler_list):
    with st.container(key="geri_bar_takim"):
        if st.button("←", key="takim_geri_btn", type="tertiary"):
            st.session_state["secilen_takim"] = None
            for k in ("takim", "takim_ad"):
                if k in st.query_params:
                    del st.query_params[k]
            st.rerun()

    bilgi, fikstur, kadrolar_dict = takim_profili_getir(takim_secim["id"])

    takim_adi = bilgi.get("displayName") or takim_secim["ad"]
    logos = bilgi.get("logos", [])
    logo_url = logos[0]["href"] if logos else takim_secim.get("logo", "")

    biten_maclar = []
    for ev in fikstur:
        comp = ev.get("competitions", [{}])[0]
        if comp.get("status", {}).get("type", {}).get("state") != "post":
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
            biten_maclar.append((ev.get("date", ""), "G" if s_biz > s_rakip else ("M" if s_biz < s_rakip else "B")))
        except Exception:
            continue

    biten_maclar.sort(key=lambda x: x[0])
    form_html = "".join(f"<span class='form-kutu form-{s}'>{s}</span>" for s in [x[1] for x in biten_maclar[-5:]])
    if not form_html:
        form_html = "<span style='font-size:12px; opacity:0.65;'>Son 5 maç verisi bulunamadı</span>"
    logo_img = f"<img src='{logo_url}' width='82' height='82' style='object-fit:contain; margin-bottom:8px;'>" if logo_url else ""

    takim_fav = takim_adi in favoriler_list
    with st.container(border=True):
        with st.container(key="profil_ust"):
            c_bos, c_logo, c_fav = st.columns([1, 4, 1], vertical_alignment="center")
            with c_logo:
                st.markdown(f"<div style='text-align:center;'>{logo_img}</div>", unsafe_allow_html=True)
            with c_fav:
                if st.button(
                    "⭐" if takim_fav else "☆",
                    key=f"profil_fav_{takim_secim['id']}",
                    use_container_width=True,
                    help="Favorilere ekle/çıkar",
                ):
                    _favori_degistir(takim_adi)

        st.markdown(
            f"<div style='text-align:center; padding-bottom:4px;'>"
            f"<h2 style='margin:4px 0 10px 0; font-size:22px;'>{takim_adi}</h2>"
            f"<div style='font-size:11px; opacity:0.7; margin-bottom:6px;'>Son 5 Maç Formu</div><div>{form_html}</div></div>",
            unsafe_allow_html=True,
        )

    tab_fikstur, tab_kadro = st.tabs(["📅 Fikstür", "👥 Kadro"])
    with tab_fikstur:
        if not fikstur:
            st.info("Bu takım için fikstür bilgisi bulunamadı.")
        else:
            gelecek_maclar = sorted(
                [e for e in fikstur if e.get("competitions", [{}])[0].get("status", {}).get("type", {}).get("state") != "post"],
                key=lambda x: x.get("date", ""),
            )
            oynanan_maclar = sorted(
                [e for e in fikstur if e.get("competitions", [{}])[0].get("status", {}).get("type", {}).get("state") == "post"],
                key=lambda x: x.get("date", ""),
                reverse=True,
            )

            fikstur_filtre = (
                st.segmented_control(
                    "Fikstür Filtre",
                    options=["⏭️ Gelecek Maçlar", "✅ Oynanan Maçlar"],
                    default="⏭️ Gelecek Maçlar",
                    label_visibility="collapsed",
                )
                or "⏭️ Gelecek Maçlar"
            )

            secili_liste = gelecek_maclar if fikstur_filtre == "⏭️ Gelecek Maçlar" else oynanan_maclar
            if not secili_liste:
                st.info("Bu kategoride maç bulunamadı.")
            else:
                for ev in secili_liste:
                    _fikstur_karti_ciz(ev, favoriler_list)

    with tab_kadro:
        if not kadrolar_dict:
            st.info("Bu takım için kadro istatistiği bulunamadı.")
        else:
            secenekler = ["🌐 Tümü"] + list(kadrolar_dict.keys())
            secilen_kadro = (
                st.segmented_control(
                    "Kadro Turnuva",
                    options=secenekler,
                    default="🌐 Tümü",
                    label_visibility="collapsed",
                )
                or "🌐 Tümü"
            )

            if secilen_kadro == "🌐 Tümü":
                kadro_tablosu_ciz(_tum_kadrolari_birlestir(kadrolar_dict))
            else:
                kadro_tablosu_ciz(kadrolar_dict[secilen_kadro])


def _sayi_cevir(val):
    if val is None:
        return 0.0
    try:
        return float(str(val).replace("%", "").strip())
    except Exception:
        return 0.0


def _favori_degistir(takim_adi):
    fav_veri = st.session_state["favoriler"]
    if takim_adi in fav_veri["futbol"]:
        fav_veri["futbol"].remove(takim_adi)
    else:
        fav_veri["futbol"].append(takim_adi)
    st.session_state["favoriler"] = fav_veri
    favorileri_kaydet(fav_veri)
    st.rerun()


def _kisa_isim(ad):
    parcalar = (ad or "").strip().split()
    if len(parcalar) <= 1:
        return ad or "-"
    return f"{parcalar[0][0]}. {parcalar[-1]}"


def _mevki_sirasi(p):
    # ESPN'in 1-11 klasik mevki numaralarını gerçek saha (hat, sol-sağ) konumuna çevir
    yer_harita = {
        1:  (0,  0.0),   # Kaleci
        3:  (1, -1.0),   # Sol Bek
        6:  (1, -0.3),   # Sol Stoper
        5:  (1,  0.3),   # Sağ Stoper
        2:  (1,  1.0),   # Sağ Bek
        4:  (2, -0.4),   # Ön Libero / Merkez Sol
        8:  (2,  0.4),   # Merkez Orta Sağ
        11: (3, -1.0),   # Sol Kanat
        10: (3,  0.0),   # 10 Numara / Ofansif Orta
        7:  (3,  1.0),   # Sağ Kanat
        9:  (4,  0.0),   # Santrfor
    }

    try:
        fp = int(p.get("formationPlace") or 0)
    except Exception:
        fp = 0

    if fp in yer_harita:
        return yer_harita[fp]

    pos = p.get("position") or {}
    kis = (pos.get("abbreviation") or "").upper()
    ad = (pos.get("name") or "").lower()

    if kis in ("G", "GK") or "goalkeeper" in ad:
        hat = 0
    elif kis in ("D", "DF", "CB", "CD", "LB", "RB", "LWB", "RWB") or "defender" in ad:
        hat = 1
    elif kis in ("DM", "CDM", "CM", "M", "MF") or "midfielder" in ad:
        hat = 2
    elif kis in ("AM", "CAM", "LW", "RW", "LM", "RM") or "winger" in ad:
        hat = 3
    else:
        hat = 4

    taraf = -1.0 if ("left" in ad or kis.startswith("L")) else (1.0 if ("right" in ad or kis.startswith("R")) else 0.0)
    return (hat, taraf)


def _dizilis_satirlari(takim_obj):
    oyuncular = [p for p in takim_obj.get("roster", []) if p.get("starter")]
    if not oyuncular:
        return []

    oyuncular.sort(key=lambda p: _mevki_sirasi(p)[0])

    dizilis_str = takim_obj.get("formation") or ""
    sayilar = [int(x) for x in dizilis_str.split("-") if x.isdigit()]
    if sayilar and sum(sayilar) + 1 == len(oyuncular):
        gruplar = [1] + sayilar
        satirlar, idx = [], 0
        for adet in gruplar:
            satir = oyuncular[idx:idx + adet]
            satir.sort(key=lambda p: _mevki_sirasi(p)[1])
            satirlar.append(satir)
            idx += adet
        return satirlar

    hatlar = {}
    for p in oyuncular:
        h = _mevki_sirasi(p)[0]
        hatlar.setdefault(h, []).append(p)
    sonuc = []
    for k in sorted(hatlar.keys()):
        satir = hatlar[k]
        satir.sort(key=lambda p: _mevki_sirasi(p)[1])
        sonuc.append(satir)
    return sonuc


def _saha_html_olustur(ev_takim, dep_takim):
    def _oyuncu_kutusu(p, sinif):
        ath = p.get("athlete") or {}
        ad = _kisa_isim(ath.get("shortName") or ath.get("displayName") or "-")
        no = p.get("jersey", "")
        return (
            f"<div class='saha-oyuncu'>"
            f"<div class='saha-avatar {sinif}'><span>{no or '•'}</span></div>"
            f"<div class='saha-isim'><span class='saha-no'>{no}</span> {ad}</div>"
            f"</div>"
        )

    ev_satirlar = _dizilis_satirlari(ev_takim)
    dep_satirlar = list(reversed(_dizilis_satirlari(dep_takim)))

    ev_html = ""
    for satir in ev_satirlar:
        ev_html += "<div class='saha-satir'>" + "".join(_oyuncu_kutusu(p, "ev-renk") for p in satir) + "</div>"

    dep_html = ""
    for satir in dep_satirlar:
        dep_html += "<div class='saha-satir'>" + "".join(_oyuncu_kutusu(p, "dep-renk") for p in satir) + "</div>"

    ev_ad = (ev_takim.get("team") or {}).get("displayName", "")
    dep_ad = (dep_takim.get("team") or {}).get("displayName", "")
    ev_diz = ev_takim.get("formation") or ""
    dep_diz = dep_takim.get("formation") or ""

    return (
        f"<div class='saha-kapsayici'>"
        f"<div class='saha-ust-etiket'><span class='nokta-ev'></span> {ev_ad} {f'({ev_diz})' if ev_diz else ''}</div>"
        f"<div class='saha-ceza-ust'></div>"
        f"<div class='saha-yari'>{ev_html}</div>"
        f"<div class='saha-orta-cizgi'><div class='saha-orta-daire'></div></div>"
        f"<div class='saha-yari'>{dep_html}</div>"
        f"<div class='saha-ceza-alt'></div>"
        f"<div class='saha-alt-etiket'><span class='nokta-dep'></span> {dep_ad} {f'({dep_diz})' if dep_diz else ''}</div>"
        f"</div>"
    )


def mac_detay_ekrani_ciz(mac, favoriler_list):
    with st.container(key="geri_bar_mac"):
        if st.button("←", key="mac_geri_btn", type="tertiary"):
            st.session_state["secilen_mac"] = None
            if "mac" in st.query_params:
                del st.query_params["mac"]
            st.rerun()

    ev_fav = mac["ev"] in favoriler_list
    dep_fav = mac["deplasman"] in favoriler_list
    durum = mac.get("durum", "pre")

    if durum == "live":
        skor_renk = "#ff5c5c"
        rozet = f"<span class='durum-rozet rozet-live'><span class='live-dot'></span>{mac['saat']}</span>"
    elif durum == "post":
        skor_renk = "#f8fafc"
        rozet = f"<span class='durum-rozet rozet-post'>{mac['saat']}</span>"
    else:
        skor_renk = "#cbd5e1"
        rozet = f"<span class='durum-rozet rozet-pre'>{mac['saat']}</span>"

    ev_logo_h = f"<img src='{mac.get('ev_logo', '')}' class='detay-logo'>" if mac.get("ev_logo") else ""
    dep_logo_h = f"<img src='{mac.get('dep_logo', '')}' class='detay-logo'>" if mac.get("dep_logo") else ""

    with st.container(key="mac_detay_ust"):
        ust_bilgi = f"🏆 {mac.get('lig', '')}"
        if mac.get("stadyum"):
            ust_bilgi += f" · 🏟️ {mac['stadyum']}"
        st.markdown(f"<div class='detay-lig-bilgi'>{ust_bilgi}</div>", unsafe_allow_html=True)

        with st.container(key="detay_skor_satir"):
            c_fev, c_lev, c_skor, c_ldep, c_fdep = st.columns([1, 2, 3, 2, 1], vertical_alignment="center")
            with c_fev:
                if st.button("⭐" if ev_fav else "☆", key=f"dfav_ev_{mac['id']}", type="tertiary"):
                    _favori_degistir(mac["ev"])
            with c_lev:
                st.markdown(f"<div class='detay-logo-kutu'>{ev_logo_h}</div>", unsafe_allow_html=True)
            with c_skor:
                st.markdown(
                    f"<div class='detay-skor-kutu'>"
                    f"<div class='detay-skor' style='color:{skor_renk};'>{mac['skor']}</div>"
                    f"<div>{rozet}</div></div>",
                    unsafe_allow_html=True,
                )
            with c_ldep:
                st.markdown(f"<div class='detay-logo-kutu'>{dep_logo_h}</div>", unsafe_allow_html=True)
            with c_fdep:
                if st.button("⭐" if dep_fav else "☆", key=f"dfav_dep_{mac['id']}", type="tertiary"):
                    _favori_degistir(mac["deplasman"])

        with st.container(key="detay_isim_satir"):
            i_ev, i_dep = st.columns(2, vertical_alignment="center")
            with i_ev:
                if mac.get("ev_id"):
                    if st.button(mac["ev"], key=f"d_ev_btn_{mac['id']}", type="tertiary", use_container_width=True):
                        st.session_state["secilen_takim"] = {"id": mac["ev_id"], "ad": mac["ev"], "logo": mac.get("ev_logo", "")}
                        st.query_params["takim"] = str(mac["ev_id"])
                        st.query_params["takim_ad"] = mac["ev"]
                        st.rerun()
                else:
                    st.markdown(f"<div class='detay-takim-ad'>{mac['ev']}</div>", unsafe_allow_html=True)
            with i_dep:
                if mac.get("dep_id"):
                    if st.button(mac["deplasman"], key=f"d_dep_btn_{mac['id']}", type="tertiary", use_container_width=True):
                        st.session_state["secilen_takim"] = {"id": mac["dep_id"], "ad": mac["deplasman"], "logo": mac.get("dep_logo", "")}
                        st.query_params["takim"] = str(mac["dep_id"])
                        st.query_params["takim_ad"] = mac["deplasman"]
                        st.rerun()
                else:
                    st.markdown(f"<div class='detay-takim-ad'>{mac['deplasman']}</div>", unsafe_allow_html=True)

    olaylar, istatistikler, kadrolar, sakatlar = mac_detaylarini_getir(mac["slug"], mac["id"])

    with st.container(key="mac_detay_alt"):
        tab_olay, tab_kadro, tab_ist, tab_puan = st.tabs(["⏱️ Olay", "📋 İlk 11", "📊 İstatistik", "🏆 Puan"])

        with tab_olay:
            gosterilen = False
            for ev in olaylar:
                dk_str = (ev.get("clock") or {}).get("displayValue") or ""
                takim = (ev.get("team") or {}).get("displayName", "")
                tip = ((ev.get("type") or {}).get("text") or "").lower()
                katilimcilar = [p.get("athlete", {}).get("displayName", "") for p in ev.get("participants", []) if p.get("athlete")]
                oyuncu, ikinci = (katilimcilar[0] if katilimcilar else ""), (katilimcilar[1] if len(katilimcilar) > 1 else "")

                gol_mu = False
                if "own goal" in tip:
                    metin = f"⚽ <b>{oyuncu}</b> <i>(Kendi Kalesine)</i>"
                    gol_mu = True
                elif ("penalty" in tip and "goal" in tip) or "penalty - scored" in tip:
                    metin = f"⚽ <b>{oyuncu}</b> <i>(Penaltı)</i>"
                    gol_mu = True
                elif "goal" in tip:
                    metin = f"⚽ <b>{oyuncu}</b>" + (f" <i>(Asist: {ikinci})</i>" if ikinci else "")
                    gol_mu = True
                elif "red card" in tip:
                    metin = f"🟥 <b>{oyuncu}</b>"
                elif "yellow card" in tip:
                    metin = f"🟨 <b>{oyuncu}</b>"
                elif "substitution" in tip:
                    metin = f"🔄 ⬆️ <b>{oyuncu}</b> / ⬇️ {ikinci}" if ikinci else f"🔄 <b>{oyuncu}</b>"
                else:
                    continue

                gosterilen = True
                ev_mi = takim == mac["ev"]

                if gol_mu:
                    kutu_stil = (
                        "background: linear-gradient(135deg, rgba(22, 163, 74, 0.42), rgba(21, 128, 61, 0.30)); "
                        "border: 1px solid rgba(74, 222, 128, 0.65); "
                        "color: #ffffff; "
                        "box-shadow: 0 2px 10px rgba(22, 163, 74, 0.22);"
                    )
                    dk_renk = "#86efac"
                    takim_renk = "#dcfce7"
                else:
                    kutu_stil = "background: rgba(255,255,255,0.08); color: #f8fafc;"
                    dk_renk = "#ff6b6b"
                    takim_renk = "#cbd5e1"

                st.markdown(
                    f"<div style='display:flex; justify-content:{'flex-start' if ev_mi else 'flex-end'}; margin:6px 0;'>"
                    f"<div style='text-align:{'left' if ev_mi else 'right'}; font-size:13px; padding:7px 11px; border-radius:10px; max-width:88%; {kutu_stil}'>"
                    f"<span style='color:{dk_renk}; font-weight:800;'>{dk_str}</span> · <span style='color:{takim_renk}; font-size:11px;'>{takim}</span><br>{metin}</div></div>",
                    unsafe_allow_html=True,
                )
            if not gosterilen:
                st.info("Henüz gol, kart veya değişiklik yok.")

        with tab_kadro:
            if len(kadrolar) < 2:
                st.info("Kadro bilgisi henüz açıklanmadı (genelde maçtan 45-60 dk önce düşer).")
            else:
                ev_k = next((t for t in kadrolar if t.get("homeAway") == "home"), kadrolar[0])
                dep_k = next((t for t in kadrolar if t.get("homeAway") == "away"), kadrolar[1])

                st.markdown(_saha_html_olustur(ev_k, dep_k), unsafe_allow_html=True)

                ev_ad = (ev_k.get("team") or {}).get("displayName", mac["ev"])
                dep_ad = (dep_k.get("team") or {}).get("displayName", mac["deplasman"])
                secilen_yedek_takim = (
                    st.segmented_control(
                        "Yedek Takım",
                        options=[ev_ad, dep_ad],
                        default=ev_ad,
                        key=f"yedek_sec_{mac['id']}",
                        label_visibility="collapsed",
                    )
                    or ev_ad
                )

                aktif_k = ev_k if secilen_yedek_takim == ev_ad else dep_k
                aktif_id = str((aktif_k.get("team") or {}).get("id") or (mac.get("ev_id") if secilen_yedek_takim == ev_ad else mac.get("dep_id")) or "")
                yedekler = [p for p in aktif_k.get("roster", []) if not p.get("starter")]

                st.markdown("**🪑 Yedekler**")
                if not yedekler:
                    st.caption("Yedek oyuncu bilgisi bulunamadı.")
                else:
                    y_satir = ""
                    for p in yedekler:
                        ath = p.get("athlete") or {}
                        pos = (p.get("position") or {}).get("abbreviation") or ""
                        y_satir += (
                            f"<tr>"
                            f"<td class='orta' style='width:34px; opacity:0.7;'>{p.get('jersey', '-')}</td>"
                            f"<td class='sol'><b>{ath.get('displayName', '-')}</b></td>"
                            f"<td class='orta' style='width:42px; opacity:0.75; font-size:11px;'>{pos}</td>"
                            f"</tr>"
                        )
                    st.markdown(f"<table class='veri-tablo'><tbody>{y_satir}</tbody></table>", unsafe_allow_html=True)

                # Sakat & Eksik / Maç Kadrosunda Olmayanlar
                takim_sakat = []
                for grp in (sakatlar or []):
                    g_ad = (grp.get("team") or {}).get("displayName", "")
                    if g_ad == secilen_yedek_takim:
                        takim_sakat = grp.get("injuries", [])
                        break

                if takim_sakat:
                    st.markdown("**🚑 Sakat & Eksik Oyuncular**")
                    s_satir = ""
                    for inj in takim_sakat:
                        ath = inj.get("athlete") or {}
                        durum_s = inj.get("status") or (inj.get("details") or {}).get("type") or "Eksik"
                        s_satir += (
                            f"<tr>"
                            f"<td class='sol'><b>{ath.get('displayName', '-')}</b></td>"
                            f"<td class='orta' style='color:#fca5a5; font-size:11.5px;'>{durum_s}</td>"
                            f"</tr>"
                        )
                    st.markdown(f"<table class='veri-tablo'><tbody>{s_satir}</tbody></table>", unsafe_allow_html=True)
                else:
                    st.markdown("**🚫 Maç Kadrosunda Olmayanlar**")
                    sezon_kadro = takim_kadro_getir(mac["slug"], aktif_id)
                    mactaki_idler = {str((p.get("athlete") or {}).get("id") or "") for p in aktif_k.get("roster", [])}
                    mactaki_adlar = {((p.get("athlete") or {}).get("displayName") or "").lower() for p in aktif_k.get("roster", [])}

                    eksikler = [
                        p for p in sezon_kadro
                        if str(p.get("id") or "") not in mactaki_idler
                        and (p.get("displayName") or "").lower() not in mactaki_adlar
                    ]

                    if not eksikler:
                        st.caption("Kadro dışı veya eksik oyuncu bulunamadı.")
                    else:
                        e_satir = ""
                        for p in eksikler:
                            pos = (p.get("position") or {}).get("abbreviation") or ""
                            e_satir += (
                                f"<tr>"
                                f"<td class='orta' style='width:34px; opacity:0.65;'>{p.get('jersey', '-')}</td>"
                                f"<td class='sol'><b>{p.get('displayName', '-')}</b></td>"
                                f"<td class='orta' style='width:42px; color:#fca5a5; font-size:11px;'>{pos}</td>"
                                f"</tr>"
                            )
                        st.markdown(f"<table class='veri-tablo'><tbody>{e_satir}</tbody></table>", unsafe_allow_html=True)

        with tab_ist:
            if len(istatistikler) < 2:
                st.info("Maç istatistikleri henüz oluşmadı.")
            else:
                ev_b = next((t for t in istatistikler if t.get("homeAway") == "home"), istatistikler[0])
                dep_b = next((t for t in istatistikler if t.get("homeAway") == "away"), istatistikler[1])
                ev_s = {s["name"]: s.get("displayValue") for s in ev_b.get("statistics", [])}
                dep_s = {s["name"]: s.get("displayValue") for s in dep_b.get("statistics", [])}
                goster = [
                    ("possessionPct", "Topla Oynama (%)", "%"), ("totalShots", "Toplam Şut", ""),
                    ("shotsOnTarget", "İsabetli Şut", ""), ("wonCorners", "Korner", ""),
                    ("foulsCommitted", "Faul", ""), ("offsides", "Ofsayt", ""),
                    ("yellowCards", "Sarı Kart", ""), ("redCards", "Kırmızı Kart", ""),
                ]
                satir_var = False
                for api_ad, tr_ad, ek in goster:
                    v1, v2 = ev_s.get(api_ad), dep_s.get(api_ad)
                    if v1 is None and v2 is None:
                        continue
                    satir_var = True
                    n1, n2 = _sayi_cevir(v1), _sayi_cevir(v2)
                    toplam = n1 + n2
                    yuzde_ev = round((n1 / toplam) * 100, 1) if toplam > 0 else 50.0
                    yuzde_dep = round(100.0 - yuzde_ev, 1)
                    st.markdown(
                        f"<div class='ist-satir'>"
                        f"<div class='ist-ust'>"
                        f"<b style='width:25%; text-align:left;'>{f'{v1}{ek}' if v1 is not None else '0'}</b>"
                        f"<span style='width:50%; text-align:center; color:#cbd5e1;'>{tr_ad}</span>"
                        f"<b style='width:25%; text-align:right;'>{f'{v2}{ek}' if v2 is not None else '0'}</b></div>"
                        f"<div class='ist-bar-wrap'>"
                        f"<div class='ist-bar-ev' style='width:{yuzde_ev}%;'></div>"
                        f"<div class='ist-bar-dep' style='width:{yuzde_dep}%;'></div>"
                        f"</div></div>",
                        unsafe_allow_html=True,
                    )
                if not satir_var:
                    st.info("Maç istatistikleri henüz oluşmadı.")

        with tab_puan:
            canli_tablo, p_hata = canli_puan_durumu_hesapla(mac["slug"])
            if p_hata:
                st.error(p_hata)
            elif not canli_tablo:
                st.info("Bu lig için puan durumu bulunamadı.")
            else:
                puan_tablosu_ciz(canli_tablo, mac["slug"], favoriler_list, vurgulu_takimlar=[mac["ev"], mac["deplasman"]])


def mac_karti_ciz(mac, favoriler, siralama_map=None):
    lig_sira = (siralama_map or {}).get(mac["lig"], {})
    durum = mac.get("durum", "pre")
    sinif = f"kart_{durum}"

    ev_yildiz = "⭐ " if mac["ev"] in favoriler else ""
    dep_yildiz = " ⭐" if mac["deplasman"] in favoriler else ""
    ev_sira = lig_sira.get(mac["ev"])
    dep_sira = lig_sira.get(mac["deplasman"])
    ev_etiket = f"{ev_yildiz}({ev_sira}.) {mac['ev']}" if ev_sira else f"{ev_yildiz}{mac['ev']}"
    dep_etiket = f"{mac['deplasman']} ({dep_sira}.){dep_yildiz}" if dep_sira else f"{mac['deplasman']}{dep_yildiz}"

    ev_img = f"<img src='{mac.get('ev_logo', '')}' width='19' height='19' style='object-fit:contain; display:block;'>" if mac.get("ev_logo") else ""
    dep_img = f"<img src='{mac.get('dep_logo', '')}' width='19' height='19' style='object-fit:contain; display:block;'>" if mac.get("dep_logo") else ""

    with st.container(border=True, key=f"mac_kart_{mac['id']}_{sinif}"):
        c_ev, c_evl, c_skor, c_depl, c_dep = st.columns([4, 1, 2, 1, 4], vertical_alignment="center")
        with c_ev:
            if st.button(ev_etiket, key=f"mk_ev_{mac['id']}", type="tertiary", use_container_width=True):
                if mac.get("ev_id"):
                    st.session_state["secilen_takim"] = {"id": mac["ev_id"], "ad": mac["ev"], "logo": mac.get("ev_logo", "")}
                    st.query_params["takim"] = str(mac["ev_id"])
                    st.query_params["takim_ad"] = mac["ev"]
                    st.rerun()
        with c_evl:
            st.markdown(ev_img, unsafe_allow_html=True)
        with c_skor:
            if st.button(f"{mac['skor']}  \n{mac['saat']}", key=f"mk_sk_{mac['id']}", type="tertiary", use_container_width=True):
                st.session_state["secilen_mac"] = mac
                st.query_params["mac"] = str(mac["id"])
                st.rerun()
        with c_depl:
            st.markdown(dep_img, unsafe_allow_html=True)
        with c_dep:
            if st.button(dep_etiket, key=f"mk_dep_{mac['id']}", type="tertiary", use_container_width=True):
                if mac.get("dep_id"):
                    st.session_state["secilen_takim"] = {"id": mac["dep_id"], "ad": mac["deplasman"], "logo": mac.get("dep_logo", "")}
                    st.query_params["takim"] = str(mac["dep_id"])
                    st.query_params["takim_ad"] = mac["deplasman"]
                    st.rerun()
