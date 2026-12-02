import json
import os
from datetime import datetime, timedelta, timezone
import streamlit as st

try:
    import extra_streamlit_components as stx
except ImportError:
    stx = None

FAVORI_DOSYASI = "favoriler.json"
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


def _favori_formati(veri):
    if isinstance(veri, str):
        try:
            veri = json.loads(veri)
        except Exception:
            return None
    if isinstance(veri, dict):
        return {
            "futbol": list(veri.get("futbol", [])),
            "f1": list(veri.get("f1", [])),
        }
    return None


def favorileri_yukle():
    if os.path.exists(FAVORI_DOSYASI):
        try:
            with open(FAVORI_DOSYASI, "r", encoding="utf-8") as f:
                temiz = _favori_formati(json.load(f))
                if temiz:
                    return temiz
        except Exception:
            pass
    return {"futbol": [], "f1": []}


def cookie_baslat():
    """Tarayıcı çerezini okur ve favorileri session_state ile eşitler."""
    if stx is None:
        return
    cm = stx.CookieManager(key="saha_pist_cm")
    st.session_state["_cookie_manager"] = cm

    if not st.session_state.get("_cookie_okundu"):
        ham = cm.get(COOKIE_ADI)
        if ham is not None:
            temiz = _favori_formati(ham)
            if temiz:
                st.session_state["favoriler"] = temiz
            st.session_state["_cookie_okundu"] = True


def favorileri_kaydet(favoriler):
    st.session_state["_cookie_okundu"] = True
    cm = st.session_state.get("_cookie_manager")
    if cm is not None:
        try:
            cm.set(
                COOKIE_ADI,
                json.dumps(favoriler, ensure_ascii=False),
                expires_at=datetime.now() + timedelta(days=365),
            )
        except Exception:
            pass
    try:
        with open(FAVORI_DOSYASI, "w", encoding="utf-8") as f:
            json.dump(favoriler, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
