import base64
import json
from datetime import timedelta, timezone
import requests
import streamlit as st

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


def _github_ayarlar():
    try:
        return st.secrets["GITHUB_TOKEN"], st.secrets["GITHUB_REPO"]
    except Exception:
        return None, None


def _github_dosya_oku():
    token, repo = _github_ayarlar()
    if not token or not repo:
        return {}, None
    url = f"https://api.github.com/repos/{repo}/contents/{FAVORI_DOSYASI}"
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    try:
        r = requests.get(url, headers=headers, timeout=10)
        if r.status_code == 200:
            data = r.json()
            icerik = base64.b64decode(data["content"]).decode("utf-8")
            veri = json.loads(icerik)
            return (veri if isinstance(veri, dict) else {}), data.get("sha")
    except Exception:
        pass
    return {}, None


def favorileri_yukle(profil=None):
    p = (profil if profil is not None else st.session_state.get("profil_adi", "")).strip().lower()
    if not p:
        return {"futbol": [], "f1": []}
    tum_veri, _ = _github_dosya_oku()
    kullanici_veri = tum_veri.get(p)
    if isinstance(kullanici_veri, dict):
        return {
            "futbol": list(kullanici_veri.get("futbol", [])),
            "f1": list(kullanici_veri.get("f1", [])),
        }
    return {"futbol": [], "f1": []}


def favorileri_kaydet(favoriler, profil=None):
    p = (profil if profil is not None else st.session_state.get("profil_adi", "")).strip().lower()
    token, repo = _github_ayarlar()
    if not token or not repo:
        st.error("❌ Secrets eksik: GITHUB_TOKEN veya GITHUB_REPO bulunamadı.")
        return

    tum_veri, sha = _github_dosya_oku()
    tum_veri[p] = {
        "futbol": list(favoriler.get("futbol", [])),
        "f1": list(favoriler.get("f1", [])),
    }

    url = f"https://api.github.com/repos/{repo}/contents/{FAVORI_DOSYASI}"
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    payload = {
        "message": f"Favoriler guncellendi ({p})",
        "content": base64.b64encode(
            json.dumps(tum_veri, ensure_ascii=False, indent=2).encode("utf-8")
        ).decode("utf-8"),
    }
    if sha:
        payload["sha"] = sha
    try:
        r = requests.put(url, headers=headers, json=payload, timeout=10)
        if r.status_code in (200, 201):
            st.toast("✅ Favori GitHub'a kaydedildi!")
        else:
            st.error(f"❌ GitHub hatası ({r.status_code}): {r.json().get('message', '')}")
    except Exception as ex:
        st.error(f"❌ Bağlantı hatası: {ex}")
