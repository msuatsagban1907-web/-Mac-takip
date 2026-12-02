import json
from datetime import timedelta, timezone
import streamlit as st

COOKIE_ADI = "saha_pist_favoriler"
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


def favorileri_yukle():
    ctrl = st.session_state.get("_cookie_ctrl")
    if ctrl:
        try:
            veri = ctrl.get(COOKIE_ADI)
            if isinstance(veri, str):
                veri = json.loads(veri)
            if isinstance(veri, dict):
                return {
                    "futbol": list(veri.get("futbol", [])),
                    "f1": list(veri.get("f1", [])),
                }
        except Exception:
            pass
    return {"futbol": [], "f1": []}


def favorileri_kaydet(favoriler):
    ctrl = st.session_state.get("_cookie_ctrl")
    if ctrl:
        try:
            ctrl.set(
                COOKIE_ADI,
                json.dumps(favoriler, ensure_ascii=False),
                max_age=31536000,  # 1 yıl tarayıcıda saklar
            )
        except Exception:
            pass
