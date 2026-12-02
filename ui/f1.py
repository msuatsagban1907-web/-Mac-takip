from datetime import datetime, timezone
import streamlit as st
from config import TR_TZ, favorileri_kaydet
from api.f1 import (
    f1_pilotlar_siralamasi_getir,
    f1_siralama_sonucu_getir,
    f1_takimlar_siralamasi_getir,
    f1_takvim_getir,
    f1_yaris_sonucu_getir,
)


def _tr_saat_cevir(tarih_str, saat_str):
    if not tarih_str:
        return "-"
    try:
        if saat_str:
            dt_utc = datetime.strptime(f"{tarih_str}T{saat_str[:8]}", "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
            return dt_utc.astimezone(TR_TZ).strftime("%d.%m.%Y %H:%M")
        return datetime.strptime(tarih_str, "%Y-%m-%d").strftime("%d.%m.%Y")
    except Exception:
        return f"{tarih_str} {saat_str or ''}".strip()


def f1_sekmesini_ciz(secilen_tarih, favoriler):
    yil = secilen_tarih.year
    f1_tab1, f1_tab2, f1_tab3 = st.tabs(["🏁 Takvim & Sonuçlar", "🏆 Pilotlar", "🏎️ Takımlar"])

    with f1_tab1:
        yarislar, hata = f1_takvim_getir(yil)
        if hata:
            st.error(hata)
            return
        if not yarislar:
            st.info(f"{yil} sezonu için F1 takvimi bulunamadı.")
            return

        # Seçilen tarihe göre sıradaki / en son yarışı otomatik seç
        varsayilan_idx = len(yarislar) - 1
        tarih_str = secilen_tarih.strftime("%Y-%m-%d")
        for i, r in enumerate(yarislar):
            if r.get("date", "") >= tarih_str:
                varsayilan_idx = i
                break

        yaris_secenekleri = {f"R{r['round']} · {r['raceName']}": r for r in yarislar}
        secilen_etiket = st.selectbox("Grand Prix Seç", list(yaris_secenekleri.keys()), index=varsayilan_idx)
        yaris = yaris_secenekleri[secilen_etiket]
        pist = yaris.get("Circuit", {})
        konum = pist.get("Location", {})

        with st.container(border=True):
            st.markdown(f"### 🏁 {yaris['raceName']}")
            st.caption(f"📍 {pist.get('circuitName', '')} — {konum.get('locality', '')}, {konum.get('country', '')}")
            st.write(f"**Yarış (TSİ):** {_tr_saat_cevir(yaris.get('date'), yaris.get('time'))}")
            if yaris.get("Qualifying"):
                q = yaris["Qualifying"]
                st.write(f"**Sıralama (TSİ):** {_tr_saat_cevir(q.get('date'), q.get('time'))}")
            if yaris.get("Sprint"):
                sp = yaris["Sprint"]
                st.write(f"**Sprint (TSİ):** {_tr_saat_cevir(sp.get('date'), sp.get('time'))}")

        alt_tab1, alt_tab2 = st.tabs(["🏆 Yarış Sonucu", "⏱️ Sıralama Turları"])
        with alt_tab1:
            sonuclar, s_hata = f1_yaris_sonucu_getir(yil, yaris["round"])
            if s_hata:
                st.error(s_hata)
            elif not sonuclar:
                st.info("Yarış henüz tamamlanmadı.")
            else:
                satirlar = ""
                for res in sonuclar:
                    d = res.get("Driver", {})
                    c = res.get("Constructor", {})
                    ad = f"{d.get('givenName', '')} {d.get('familyName', '')}".strip()
                    yildiz = "⭐ " if ad in favoriler.get("f1", []) else ""
                    sure = (res.get("Time") or {}).get("time") or res.get("status", "-")
                    satirlar += (
                        f"<tr>"
                        f"<td class='orta' style='width:30px;'><b>{res.get('position', '-')}</b></td>"
                        f"<td class='sol'>{yildiz}<b>{ad}</b><br><span style='font-size:11px; opacity:0.65;'>{c.get('name', '')}</span></td>"
                        f"<td class='orta' style='font-size:11.5px;'>{sure}</td>"
                        f"<td class='orta' style='width:34px;'><b>{res.get('points', '0')}</b></td>"
                        f"</tr>"
                    )
                st.markdown(
                    f"<table class='veri-tablo'><thead><tr>"
                    f"<th class='orta'>#</th><th class='sol'>Pilot / Takım</th>"
                    f"<th class='orta'>Süre</th><th class='orta'>P</th>"
                    f"</tr></thead><tbody>{satirlar}</tbody></table>",
                    unsafe_allow_html=True,
                )

        with alt_tab2:
            q_sonuclar, q_hata = f1_siralama_sonucu_getir(yil, yaris["round"])
            if q_hata:
                st.error(q_hata)
            elif not q_sonuclar:
                st.info("Sıralama turları henüz tamamlanmadı.")
            else:
                satirlar = ""
                for res in q_sonuclar:
                    d = res.get("Driver", {})
                    c = res.get("Constructor", {})
                    ad = f"{d.get('givenName', '')} {d.get('familyName', '')}".strip()
                    yildiz = "⭐ " if ad in favoriler.get("f1", []) else ""
                    zaman = res.get("Q3") or res.get("Q2") or res.get("Q1") or "-"
                    satirlar += (
                        f"<tr>"
                        f"<td class='orta' style='width:30px;'><b>{res.get('position', '-')}</b></td>"
                        f"<td class='sol'>{yildiz}<b>{ad}</b><br><span style='font-size:11px; opacity:0.65;'>{c.get('name', '')}</span></td>"
                        f"<td class='orta' style='font-size:12px;'><code>{zaman}</code></td>"
                        f"</tr>"
                    )
                st.markdown(
                    f"<table class='veri-tablo'><thead><tr>"
                    f"<th class='orta'>#</th><th class='sol'>Pilot / Takım</th>"
                    f"<th class='orta'>En İyi Tur</th>"
                    f"</tr></thead><tbody>{satirlar}</tbody></table>",
                    unsafe_allow_html=True,
                )

    with f1_tab2:
        pilotlar, p_hata = f1_pilotlar_siralamasi_getir(yil)
        if p_hata:
            st.error(p_hata)
        elif not pilotlar:
            st.info("Pilotlar sıralaması henüz oluşmadı.")
        else:
            tum_pilot_adlari = [f"{p['Driver']['givenName']} {p['Driver']['familyName']}" for p in pilotlar]
            with st.sidebar:
                st.divider()
                st.header("⭐ Favori F1 Pilotları")
                yeni_f1_fav = st.multiselect(
                    "Favori pilotlar:",
                    options=tum_pilot_adlari,
                    default=[x for x in favoriler.get("f1", []) if x in tum_pilot_adlari],
                )
                if yeni_f1_fav != favoriler.get("f1", []):
                    favoriler["f1"] = yeni_f1_fav
                    favorileri_kaydet(favoriler)
                    st.rerun()

            satirlar = ""
            for p in pilotlar:
                ad = f"{p['Driver']['givenName']} {p['Driver']['familyName']}"
                takim = p["Constructors"][0]["name"] if p.get("Constructors") else ""
                yildiz = "⭐ " if ad in favoriler.get("f1", []) else ""
                satirlar += (
                    f"<tr>"
                    f"<td class='orta' style='width:30px;'><b>{p.get('position', '-')}</b></td>"
                    f"<td class='sol'>{yildiz}<b>{ad}</b><br><span style='font-size:11px; opacity:0.65;'>{takim}</span></td>"
                    f"<td class='orta' style='width:36px;'>{p.get('wins', '0')}</td>"
                    f"<td class='orta' style='width:42px;'><b>{p.get('points', '0')}</b></td>"
                    f"</tr>"
                )
            st.markdown(
                f"<table class='veri-tablo'><thead><tr>"
                f"<th class='orta'>#</th><th class='sol'>Pilot / Takım</th>"
                f"<th class='orta'>🏆</th><th class='orta'>P</th>"
                f"</tr></thead><tbody>{satirlar}</tbody></table>",
                unsafe_allow_html=True,
            )

    with f1_tab3:
        takimlar, t_hata = f1_takimlar_siralamasi_getir(yil)
        if t_hata:
            st.error(t_hata)
        elif not takimlar:
            st.info("Takımlar sıralaması henüz oluşmadı.")
        else:
            satirlar = ""
            for t in takimlar:
                satirlar += (
                    f"<tr>"
                    f"<td class='orta' style='width:30px;'><b>{t.get('position', '-')}</b></td>"
                    f"<td class='sol'><b>{t['Constructor']['name']}</b></td>"
                    f"<td class='orta' style='width:36px;'>{t.get('wins', '0')}</td>"
                    f"<td class='orta' style='width:42px;'><b>{t.get('points', '0')}</b></td>"
                    f"</tr>"
                )
            st.markdown(
                f"<table class='veri-tablo'><thead><tr>"
                f"<th class='orta'>#</th><th class='sol'>Takım</th>"
                f"<th class='orta'>🏆</th><th class='orta'>P</th>"
                f"</tr></thead><tbody>{satirlar}</tbody></table>",
                unsafe_allow_html=True,
            )
