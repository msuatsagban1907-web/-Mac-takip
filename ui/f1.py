from datetime import date
import streamlit as st
from config import favorileri_kaydet
from api.f1 import (
    f1_puan_durumu_getir,
    f1_siralama_sonucu_getir,
    f1_takvim_getir,
    f1_yaris_sonucu_getir,
    utc_to_tr,
)


def f1_sekmesini_ciz(secilen_tarih, favoriler):
    yil = secilen_tarih.year
    yarislar = f1_takvim_getir(yil)
    pilotlar, takimlar = f1_puan_durumu_getir(yil)

    with st.sidebar:
        st.divider()
        st.header("⭐ Favori F1 Pilotları")
        pilot_isimleri = sorted({f"{p['Driver']['givenName']} {p['Driver']['familyName']}" for p in pilotlar} | set(favoriler["f1"]))
        yeni_f1_fav = st.multiselect("Vurgulanacak pilotlar:", options=pilot_isimleri, default=favoriler["f1"])
        if yeni_f1_fav != favoriler["f1"]:
            favoriler["f1"] = yeni_f1_fav
            favorileri_kaydet(favoriler)
            st.rerun()

    seans_map = [
        ("FirstPractice", "1. Antrenman"), ("SecondPractice", "2. Antrenman"),
        ("ThirdPractice", "3. Antrenman"), ("SprintQualifying", "Sprint Sıralama"),
        ("Sprint", "Sprint Yarışı"), ("Qualifying", "Sıralama Turları"),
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
                q_tarih, _ = utc_to_tr(yaris.get("Qualifying", {}).get("date"), yaris.get("Qualifying", {}).get("time"))
                r_no = yaris["round"]
                yaris_tamam = bool(y_tarih and y_tarih <= bugun)
                siralama_tamam = bool(q_tarih and q_tarih <= bugun) or yaris_tamam
                durum_ikon = "✅" if yaris_tamam else ("🟡" if siralama_tamam else "⏳")

                with st.container(border=True):
                    c1, c2 = st.columns([3, 1.5])
                    c1.markdown(f"**{durum_ikon} {r_no}. {yaris['raceName']}**")
                    c1.caption(f"📍 {yaris['Circuit']['circuitName']}")
                    c2.markdown(f"<div style='text-align: right;'><b>{y_tarih.strftime('%d.%m.%Y') if y_tarih else '-'}</b><br>{y_saat}</div>", unsafe_allow_html=True)

                    if siralama_tamam:
                        if r_no in acik_f1:
                            if st.button("Sonuçları Gizle", key=f"f1_kapat_{r_no}", use_container_width=True):
                                acik_f1.remove(r_no)
                                st.rerun()
                            tab_y, tab_s = st.tabs(["🏁 Yarış", "⏱️ Sıralama"])
                            with tab_y:
                                sonuclar = f1_yaris_sonucu_getir(yil, r_no)
                                if not sonuclar:
                                    st.caption("Yarış sonuçları henüz sisteme düşmedi.")
                                for s in sonuclar:
                                    isim = f"{s['Driver']['givenName']} {s['Driver']['familyName']}"
                                    yildiz = "⭐ " if isim in favoriler["f1"] else ""
                                    st.write(f"**{s['position']}.** {yildiz}{isim} *({s['Constructor']['name']})* — **{s['points']} puan**")
                            with tab_s:
                                q_sonuclar = f1_siralama_sonucu_getir(yil, r_no)
                                if not q_sonuclar:
                                    st.caption("Sıralama turları sonuçları henüz sisteme düşmedi.")
                                for q in q_sonuclar:
                                    isim = f"{q['Driver']['givenName']} {q['Driver']['familyName']}"
                                    yildiz = "⭐ " if isim in favoriler["f1"] else ""
                                    derece = q.get("Q3") or q.get("Q2") or q.get("Q1") or "-"
                                    st.write(f"**{q['position']}.** {yildiz}{isim} *({q['Constructor']['name']})* — `{derece}`")
                        else:
                            if st.button("🏁 Sonuçları Gör", key=f"f1_ac_{r_no}", use_container_width=True):
                                acik_f1.add(r_no)
                                st.rerun()

    with f1_alt2:
        p_tab, t_tab = st.tabs(["Pilotlar", "Takımlar"])
        with p_tab:
            if not pilotlar:
                st.info("Pilotlar puan durumu henüz oluşmadı.")
            for p in pilotlar:
                isim = f"{p['Driver']['givenName']} {p['Driver']['familyName']}"
                yildiz = "⭐ " if isim in favoriler["f1"] else ""
                takim = p["Constructors"][0]["name"] if p.get("Constructors") else ""
                st.write(f"**{p['position']}.** {yildiz}{isim} *({takim})* — **{p['points']} puan**")
        with t_tab:
            if not takimlar:
                st.info("Takımlar puan durumu henüz oluşmadı.")
            for t in takimlar:
                st.write(f"**{t['position']}.** {t['Constructor']['name']} — **{t['points']} puan**")
